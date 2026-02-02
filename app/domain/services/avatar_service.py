"""Avatar and gamification service."""
from datetime import date, datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models.avatar import (
    Milestone,
    MilestoneType,
    Skin,
    UnlockType,
    UserMilestone,
    UserProgress,
    UserSkin,
)
from app.persistence.models.product import Product
from app.persistence.models.scan import ScanEvent
from app.persistence.models.user import User
from app.utils.cache import cache


class AvatarService:
    """Avatar and gamification service."""

    async def get_or_create_progress(
        self,
        db: AsyncSession,
        user: User,
    ) -> UserProgress:
        """Get or create user progress."""
        # Check cache
        cached = await cache.get_progress(str(user.id))
        if cached:
            result = await db.execute(
                select(UserProgress).where(UserProgress.user_id == user.id)
            )
            progress = result.scalar_one_or_none()
            if progress:
                return progress

        result = await db.execute(
            select(UserProgress).where(UserProgress.user_id == user.id)
        )
        progress = result.scalar_one_or_none()

        if not progress:
            progress = UserProgress(
                user_id=user.id,
                category_counts={},
            )
            db.add(progress)
            await db.flush()

        return progress

    async def record_scan(
        self,
        db: AsyncSession,
        user: User,
        product: Product,
    ) -> tuple[bool, UserProgress, list[Milestone]]:
        """Record a scan and update progress. Returns (is_unique, progress, new_milestones)."""
        progress = await self.get_or_create_progress(db, user)

        # Check if this is a unique scan
        is_unique = await self._is_unique_scan(db, user, product.barcode)

        # Update total scans
        progress.total_scans += 1

        # Update unique scans
        if is_unique:
            progress.unique_scans += 1

        # Update streak
        today = date.today()
        if progress.last_scan_date:
            days_diff = (today - progress.last_scan_date).days
            if days_diff == 1:
                progress.current_streak += 1
            elif days_diff > 1:
                progress.current_streak = 1
            # Same day: no change to streak
        else:
            progress.current_streak = 1

        progress.longest_streak = max(progress.longest_streak, progress.current_streak)
        progress.last_scan_date = today

        # Update category counts
        if product.categories:
            main_category = product.categories.split(",")[0].strip().lower()
            if main_category:
                counts = progress.category_counts or {}
                counts[main_category] = counts.get(main_category, 0) + 1
                progress.category_counts = counts

        # Update healthy choices
        if product.current_score:
            grade = product.current_score.nutri_score_grade
            if grade in ("A", "B"):
                progress.healthy_choices += 1

        await db.flush()

        # Check for new milestones
        new_milestones = await self._check_milestones(db, user, progress)

        # Invalidate cache
        await cache.delete_progress(str(user.id))

        return is_unique, progress, new_milestones

    async def _is_unique_scan(
        self,
        db: AsyncSession,
        user: User,
        barcode: str,
    ) -> bool:
        """Check if this is the first time user scans this barcode."""
        result = await db.execute(
            select(ScanEvent).where(
                and_(
                    ScanEvent.user_id == user.id,
                    ScanEvent.barcode == barcode,
                )
            ).limit(1)
        )
        return result.scalar_one_or_none() is None

    async def _check_milestones(
        self,
        db: AsyncSession,
        user: User,
        progress: UserProgress,
    ) -> list[Milestone]:
        """Check and award any newly achieved milestones."""
        # Get all milestones
        result = await db.execute(select(Milestone))
        all_milestones = list(result.scalars().all())

        # Get already achieved
        result = await db.execute(
            select(UserMilestone.milestone_id).where(UserMilestone.user_id == user.id)
        )
        achieved_ids = {row[0] for row in result.fetchall()}

        new_milestones = []

        for milestone in all_milestones:
            if milestone.id in achieved_ids:
                continue

            achieved = self._check_milestone_achievement(milestone, progress)
            if achieved:
                # Award milestone
                user_milestone = UserMilestone(
                    user_id=user.id,
                    milestone_id=milestone.id,
                )
                db.add(user_milestone)

                # Award skin if any
                if milestone.reward_skin_id:
                    await self._unlock_skin(
                        db, user, milestone.reward_skin_id, f"milestone:{milestone.code}"
                    )

                new_milestones.append(milestone)

        await db.flush()
        return new_milestones

    def _check_milestone_achievement(
        self,
        milestone: Milestone,
        progress: UserProgress,
    ) -> bool:
        """Check if milestone is achieved based on progress."""
        mtype = milestone.milestone_type

        if mtype == MilestoneType.TOTAL_SCANS.value:
            return progress.total_scans >= milestone.requirement_value
        elif mtype == MilestoneType.UNIQUE_SCANS.value:
            return progress.unique_scans >= milestone.requirement_value
        elif mtype == MilestoneType.STREAK_DAYS.value:
            return progress.current_streak >= milestone.requirement_value
        elif mtype == MilestoneType.HEALTHY_CHOICES.value:
            return progress.healthy_choices >= milestone.requirement_value
        elif mtype == MilestoneType.FIRST_SCAN.value:
            return progress.total_scans >= 1
        elif mtype == MilestoneType.CATEGORY_SCANS.value:
            if milestone.category_filter and progress.category_counts:
                count = progress.category_counts.get(milestone.category_filter, 0)
                return count >= milestone.requirement_value
        return False

    async def get_all_skins(
        self,
        db: AsyncSession,
        user: User,
    ) -> list[tuple[Skin, bool, bool]]:
        """Get all skins with unlock and equipped status."""
        # Get all skins
        result = await db.execute(select(Skin).order_by(Skin.sort_order))
        skins = list(result.scalars().all())

        # Get user's unlocked skins
        result = await db.execute(
            select(UserSkin.skin_id).where(UserSkin.user_id == user.id)
        )
        unlocked_ids = {row[0] for row in result.fetchall()}

        # Get equipped skin
        equipped_id = user.avatar_skin_id

        result = []
        for skin in skins:
            is_unlocked = skin.is_default or skin.id in unlocked_ids
            is_equipped = skin.id == equipped_id
            result.append((skin, is_unlocked, is_equipped))

        return result

    async def get_inventory(
        self,
        db: AsyncSession,
        user: User,
    ) -> list[Skin]:
        """Get user's unlocked skins."""
        # Get default skins
        result = await db.execute(
            select(Skin).where(Skin.is_default == True)
        )
        default_skins = list(result.scalars().all())

        # Get unlocked skins
        result = await db.execute(
            select(Skin)
            .join(UserSkin)
            .where(UserSkin.user_id == user.id)
        )
        unlocked_skins = list(result.scalars().all())

        # Combine and dedupe
        all_skins = {s.id: s for s in default_skins + unlocked_skins}
        return list(all_skins.values())

    async def equip_skin(
        self,
        db: AsyncSession,
        user: User,
        skin_id: UUID,
    ) -> bool:
        """Equip a skin. Returns True if successful."""
        # Check if skin is unlocked
        skins = await self.get_all_skins(db, user)
        skin_data = next((s for s in skins if s[0].id == skin_id), None)

        if not skin_data:
            return False

        skin, is_unlocked, _ = skin_data
        if not is_unlocked:
            return False

        # Equip
        user.avatar_skin_id = skin_id
        await db.flush()

        return True

    async def _unlock_skin(
        self,
        db: AsyncSession,
        user: User,
        skin_id: UUID,
        source: str,
    ) -> None:
        """Unlock a skin for user."""
        # Check if already unlocked
        result = await db.execute(
            select(UserSkin).where(
                and_(
                    UserSkin.user_id == user.id,
                    UserSkin.skin_id == skin_id,
                )
            )
        )
        if result.scalar_one_or_none():
            return

        user_skin = UserSkin(
            user_id=user.id,
            skin_id=skin_id,
            unlock_source=source,
        )
        db.add(user_skin)

    async def get_milestones_with_progress(
        self,
        db: AsyncSession,
        user: User,
    ) -> list[tuple[Milestone, bool, Optional[datetime], int, float]]:
        """Get all milestones with achievement status and progress."""
        progress = await self.get_or_create_progress(db, user)

        # Get all milestones
        result = await db.execute(select(Milestone).order_by(Milestone.sort_order))
        milestones = list(result.scalars().all())

        # Get achieved milestones
        result = await db.execute(
            select(UserMilestone).where(UserMilestone.user_id == user.id)
        )
        achieved_map = {um.milestone_id: um.achieved_at for um in result.scalars().all()}

        results = []
        for milestone in milestones:
            is_achieved = milestone.id in achieved_map
            achieved_at = achieved_map.get(milestone.id)
            current_progress = self._get_milestone_progress(milestone, progress)
            percentage = min(100.0, (current_progress / milestone.requirement_value) * 100)
            results.append((milestone, is_achieved, achieved_at, current_progress, percentage))

        return results

    def _get_milestone_progress(
        self,
        milestone: Milestone,
        progress: UserProgress,
    ) -> int:
        """Get current progress towards a milestone."""
        mtype = milestone.milestone_type

        if mtype == MilestoneType.TOTAL_SCANS.value:
            return progress.total_scans
        elif mtype == MilestoneType.UNIQUE_SCANS.value:
            return progress.unique_scans
        elif mtype == MilestoneType.STREAK_DAYS.value:
            return progress.current_streak
        elif mtype == MilestoneType.HEALTHY_CHOICES.value:
            return progress.healthy_choices
        elif mtype == MilestoneType.FIRST_SCAN.value:
            return 1 if progress.total_scans >= 1 else 0
        elif mtype == MilestoneType.CATEGORY_SCANS.value:
            if milestone.category_filter and progress.category_counts:
                return progress.category_counts.get(milestone.category_filter, 0)
        return 0


# Singleton instance
avatar_service = AvatarService()
