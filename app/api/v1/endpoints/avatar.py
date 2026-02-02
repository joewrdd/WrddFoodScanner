"""Avatar and gamification endpoints."""
from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.domain.services.avatar_service import avatar_service
from app.schemas.avatar import (
    EquipSkinRequest,
    InventoryResponse,
    MilestoneResponse,
    MilestonesResponse,
    SkinResponse,
    SkinsResponse,
    UserProgressResponse,
)

router = APIRouter(prefix="/avatar", tags=["Avatar & Gamification"])


@router.get("/progress", response_model=UserProgressResponse)
async def get_progress(
    current_user: CurrentUser,
    db: DbSession,
):
    """Get user's progress stats."""
    progress = await avatar_service.get_or_create_progress(db, current_user)
    return UserProgressResponse(
        total_scans=progress.total_scans,
        unique_scans=progress.unique_scans,
        current_streak=progress.current_streak,
        longest_streak=progress.longest_streak,
        healthy_choices=progress.healthy_choices,
        category_counts=progress.category_counts or {},
    )


@router.get("/skins", response_model=SkinsResponse)
async def get_all_skins(
    current_user: CurrentUser,
    db: DbSession,
):
    """Get all skins with unlock status."""
    skins_data = await avatar_service.get_all_skins(db, current_user)

    skins = []
    for skin, is_unlocked, is_equipped in skins_data:
        skins.append(
            SkinResponse(
                id=skin.id,
                code=skin.code,
                name=skin.name,
                description=skin.description,
                image_url=skin.image_url,
                preview_url=skin.preview_url,
                unlock_type=skin.unlock_type,
                unlock_requirement=skin.unlock_requirement,
                is_default=skin.is_default,
                is_unlocked=is_unlocked,
                is_equipped=is_equipped,
            )
        )

    return SkinsResponse(skins=skins)


@router.get("/inventory", response_model=InventoryResponse)
async def get_inventory(
    current_user: CurrentUser,
    db: DbSession,
):
    """Get user's unlocked skins."""
    skins = await avatar_service.get_inventory(db, current_user)

    return InventoryResponse(
        skins=[
            SkinResponse(
                id=s.id,
                code=s.code,
                name=s.name,
                description=s.description,
                image_url=s.image_url,
                preview_url=s.preview_url,
                unlock_type=s.unlock_type,
                unlock_requirement=s.unlock_requirement,
                is_default=s.is_default,
                is_unlocked=True,
                is_equipped=s.id == current_user.avatar_skin_id,
            )
            for s in skins
        ],
        equipped_skin_id=current_user.avatar_skin_id,
    )


@router.post("/equip", status_code=status.HTTP_200_OK)
async def equip_skin(
    request: EquipSkinRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    """Equip a skin."""
    success = await avatar_service.equip_skin(db, current_user, request.skin_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Skin not found or not unlocked",
        )

    return {"message": "Skin equipped successfully"}


@router.get("/milestones", response_model=MilestonesResponse)
async def get_milestones(
    current_user: CurrentUser,
    db: DbSession,
):
    """Get all milestones with progress."""
    milestones_data = await avatar_service.get_milestones_with_progress(db, current_user)

    milestones = []
    total_achieved = 0

    for milestone, is_achieved, achieved_at, current_progress, percentage in milestones_data:
        if is_achieved:
            total_achieved += 1

        milestones.append(
            MilestoneResponse(
                id=milestone.id,
                code=milestone.code,
                name=milestone.name,
                description=milestone.description,
                milestone_type=milestone.milestone_type,
                requirement_value=milestone.requirement_value,
                category_filter=milestone.category_filter,
                reward_skin_id=milestone.reward_skin_id,
                icon=milestone.icon,
                is_achieved=is_achieved,
                achieved_at=achieved_at,
                current_progress=current_progress,
                progress_percentage=percentage,
            )
        )

    return MilestonesResponse(
        milestones=milestones,
        total_achieved=total_achieved,
        total_milestones=len(milestones),
    )
