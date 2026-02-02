"""Additive dictionary model."""
import uuid
from enum import Enum
from typing import Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.models.base import Base, TimestampMixin


class AdditiveCategory(str, Enum):
    """Additive category."""

    PRESERVATIVE = "preservative"
    COLORANT = "colorant"
    SWEETENER = "sweetener"
    EMULSIFIER = "emulsifier"
    ANTIOXIDANT = "antioxidant"
    THICKENER = "thickener"
    FLAVOR_ENHANCER = "flavor_enhancer"
    ACIDITY_REGULATOR = "acidity_regulator"
    STABILIZER = "stabilizer"
    OTHER = "other"


class RiskLevel(str, Enum):
    """Risk level for additives."""

    SAFE = "safe"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    AVOID = "avoid"


class Additive(Base, TimestampMixin):
    """Additive dictionary model."""

    __tablename__ = "additives"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    e_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    alternative_names: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(
        String(50),
        default=AdditiveCategory.OTHER.value,
        nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Risk assessment
    risk_level: Mapped[str] = mapped_column(
        String(20),
        default=RiskLevel.SAFE.value,
        nullable=False,
    )
    health_concerns: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Regulatory status
    eu_approved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fda_approved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    halal_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    vegan_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    def __repr__(self) -> str:
        return f"<Additive {self.e_number}: {self.name}>"
