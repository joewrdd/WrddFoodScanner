"""Streak calculation tasks."""
import asyncio
from datetime import date, timedelta

from sqlalchemy import select

from app.persistence.database import get_db_context
from app.persistence.models.avatar import UserProgress
from app.utils.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task
def calculate_daily_streaks():
    """Calculate and update daily streaks for all users."""
    asyncio.run(_calculate_streaks())


async def _calculate_streaks():
    """Async calculate streaks."""
    today = date.today()
    yesterday = today - timedelta(days=1)

    async with get_db_context() as db:
        # Get all user progress records
        result = await db.execute(select(UserProgress))
        all_progress = list(result.scalars().all())

        broken_count = 0
        active_count = 0

        for progress in all_progress:
            if not progress.last_scan_date:
                continue

            # If last scan was before yesterday, streak is broken
            if progress.last_scan_date < yesterday:
                if progress.current_streak > 0:
                    progress.current_streak = 0
                    broken_count += 1
            else:
                active_count += 1

        logger.info(
            "Daily streak calculation completed",
            active_streaks=active_count,
            broken_streaks=broken_count,
        )


@celery_app.task
def check_milestone_achievements(user_id: str):
    """Check and award milestone achievements for a user."""
    asyncio.run(_check_milestones(user_id))


async def _check_milestones(user_id: str):
    """Async check milestones."""
    from uuid import UUID
    from app.domain.services.avatar_service import avatar_service
    from app.persistence.models.user import User

    async with get_db_context() as db:
        result = await db.execute(
            select(User).where(User.id == UUID(user_id))
        )
        user = result.scalar_one_or_none()

        if not user:
            logger.warning("User not found", user_id=user_id)
            return

        progress = await avatar_service.get_or_create_progress(db, user)
        new_milestones = await avatar_service._check_milestones(db, user, progress)

        if new_milestones:
            logger.info(
                "New milestones achieved",
                user_id=user_id,
                milestones=[m.code for m in new_milestones],
            )
