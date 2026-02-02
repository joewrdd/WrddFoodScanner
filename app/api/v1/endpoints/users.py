"""User endpoints."""
from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.domain.services.allergen_service import allergen_service
from app.schemas.user import (
    AllergenPreferencesUpdate,
    AllergenResponse,
    UserProfileUpdate,
    UserResponse,
)

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/profile", response_model=UserResponse)
async def get_profile(current_user: CurrentUser):
    """Get current user profile."""
    return UserResponse.model_validate(current_user)


@router.patch("/profile", response_model=UserResponse)
async def update_profile(
    request: UserProfileUpdate,
    current_user: CurrentUser,
    db: DbSession,
):
    """Update current user profile."""
    if request.display_name is not None:
        current_user.display_name = request.display_name

    await db.flush()
    return UserResponse.model_validate(current_user)


@router.get("/allergens", response_model=list[AllergenResponse])
async def get_allergens(
    current_user: CurrentUser,
    db: DbSession,
):
    """Get user's allergen preferences."""
    allergens = await allergen_service.get_user_allergens(db, current_user)
    return [AllergenResponse.model_validate(a) for a in allergens]


@router.put("/allergens", response_model=list[AllergenResponse])
async def update_allergens(
    request: AllergenPreferencesUpdate,
    current_user: CurrentUser,
    db: DbSession,
):
    """Update user's allergen preferences."""
    allergen_data = [
        {"allergen_code": a.allergen_code, "severity": a.severity}
        for a in request.allergens
    ]
    allergens = await allergen_service.update_user_allergens(
        db, current_user, allergen_data
    )
    return [AllergenResponse.model_validate(a) for a in allergens]
