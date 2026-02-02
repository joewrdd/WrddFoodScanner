"""Avatar and gamification schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class UserProgressResponse(BaseModel):
    """User progress response schema."""

    total_scans: int
    unique_scans: int
    current_streak: int
    longest_streak: int
    healthy_choices: int
    category_counts: dict[str, int]

    model_config = {"from_attributes": True}


class SkinResponse(BaseModel):
    """Skin response schema."""

    id: UUID
    code: str
    name: str
    description: Optional[str] = None
    image_url: str
    preview_url: Optional[str] = None
    unlock_type: str
    unlock_requirement: Optional[dict] = None
    is_default: bool
    is_unlocked: bool = False
    is_equipped: bool = False

    model_config = {"from_attributes": True}


class SkinsResponse(BaseModel):
    """All skins response."""

    skins: list[SkinResponse]


class InventoryResponse(BaseModel):
    """User inventory response."""

    skins: list[SkinResponse]
    equipped_skin_id: Optional[UUID] = None


class EquipSkinRequest(BaseModel):
    """Equip skin request schema."""

    skin_id: UUID


class MilestoneResponse(BaseModel):
    """Milestone response schema."""

    id: UUID
    code: str
    name: str
    description: str
    milestone_type: str
    requirement_value: int
    category_filter: Optional[str] = None
    reward_skin_id: Optional[UUID] = None
    icon: Optional[str] = None
    is_achieved: bool = False
    achieved_at: Optional[datetime] = None
    current_progress: int = 0
    progress_percentage: float = 0.0

    model_config = {"from_attributes": True}


class MilestonesResponse(BaseModel):
    """All milestones response."""

    milestones: list[MilestoneResponse]
    total_achieved: int
    total_milestones: int
