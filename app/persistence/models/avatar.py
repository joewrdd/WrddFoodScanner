"""Avatar and gamification models."""
import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.persistence.models.base import Base, TimestampMixin


class UnlockType(str, Enum):
    """Skin unlock type."""

    DEFAULT = "default"
    MILESTONE = "milestone"
    EVENT = "event"
    PURCHASE = "purchase"


class MilestoneType(str, Enum):
    """Milestone type."""

    TOTAL_SCANS = "total_scans"
    UNIQUE_SCANS = "unique_scans"
    STREAK_DAYS = "streak_days"
    CATEGORY_SCANS = "category_scans"
    FIRST_SCAN = "first_scan"
    HEALTHY_CHOICES = "healthy_choices"


class Skin(Base, TimestampMixin):
    """Avatar skin model."""

    __tablename__ = "skins"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    preview_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Unlock requirements
    unlock_type: Mapped[str] = mapped_column(
        String(50),
        default=UnlockType.MILESTONE.value,
        nullable=False,
    )
    unlock_requirement: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Ordering
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    def __repr__(self) -> str:
        return f"<Skin {self.code}: {self.name}>"


class Milestone(Base, TimestampMixin):
    """Milestone model."""

    __tablename__ = "milestones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # Requirement
    milestone_type: Mapped[str] = mapped_column(String(50), nullable=False)
    requirement_value: Mapped[int] = mapped_column(Integer, nullable=False)
    category_filter: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Reward
    reward_skin_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("skins.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Display
    icon: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    reward_skin: Mapped[Optional["Skin"]] = relationship("Skin")

    def __repr__(self) -> str:
        return f"<Milestone {self.code}: {self.name}>"


class UserSkin(Base, TimestampMixin):
    """User's unlocked skins."""

    __tablename__ = "user_skins"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skin_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("skins.id", ondelete="CASCADE"),
        nullable=False,
    )
    unlocked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    unlock_source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User")
    skin: Mapped["Skin"] = relationship("Skin")

    def __repr__(self) -> str:
        return f"<UserSkin {self.user_id} - {self.skin_id}>"


class UserProgress(Base, TimestampMixin):
    """User progress tracking."""

    __tablename__ = "user_progress"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    # Scan stats
    total_scans: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unique_scans: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Streak tracking
    current_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_scan_date: Mapped[Optional[datetime]] = mapped_column(Date, nullable=True)

    # Category counts
    category_counts: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    # Healthy choices (A/B grades scanned)
    healthy_choices: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    user: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<UserProgress {self.user_id}: {self.total_scans} scans>"


class UserMilestone(Base, TimestampMixin):
    """User achieved milestones."""

    __tablename__ = "user_milestones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    milestone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("milestones.id", ondelete="CASCADE"),
        nullable=False,
    )
    achieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    user: Mapped["User"] = relationship("User")
    milestone: Mapped["Milestone"] = relationship("Milestone")

    def __repr__(self) -> str:
        return f"<UserMilestone {self.user_id} - {self.milestone_id}>"


# Import for type hints
from app.persistence.models.user import User
