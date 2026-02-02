"""User schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserResponse(BaseModel):
    """User response schema."""

    id: UUID
    email: Optional[str] = None
    display_name: Optional[str] = None
    account_type: str
    is_guest: bool
    is_admin: bool
    email_verified: bool
    avatar_skin_id: Optional[UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    """User profile update schema."""

    display_name: Optional[str] = Field(None, max_length=100)


class AllergenPreference(BaseModel):
    """Allergen preference schema."""

    allergen_code: str = Field(..., max_length=50)
    severity: str = Field(default="moderate", pattern="^(mild|moderate|severe)$")


class AllergenPreferencesUpdate(BaseModel):
    """Update allergen preferences schema."""

    allergens: list[AllergenPreference]


class AllergenResponse(BaseModel):
    """Allergen response schema."""

    allergen_code: str
    severity: str

    model_config = {"from_attributes": True}
