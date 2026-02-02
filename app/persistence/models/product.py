"""Product-related SQLAlchemy models."""
import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.persistence.models.base import Base, TimestampMixin


class ProductType(str, Enum):
    """Product type."""

    FOOD = "food"
    BEVERAGE = "beverage"
    SUPPLEMENT = "supplement"
    UNKNOWN = "unknown"


class DataSource(str, Enum):
    """Data source for products."""

    OPEN_FOOD_FACTS = "open_food_facts"
    DSLD = "dsld"
    SPINNEYS = "spinneys"
    MANUAL = "manual"


class Product(Base, TimestampMixin):
    """Product model."""

    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    barcode: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    product_type: Mapped[str] = mapped_column(
        String(50),
        default=ProductType.FOOD.value,
        nullable=False,
    )
    source: Mapped[str] = mapped_column(
        String(50),
        default=DataSource.OPEN_FOOD_FACTS.value,
        nullable=False,
    )

    # Basic info
    name: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    brand: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    categories: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    image_cached_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Nutrition per 100g/100ml
    energy_kcal: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    energy_kj: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    saturated_fat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    carbohydrates: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sugars: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fiber: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    protein: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    salt: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sodium: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Additional nutrition
    fruits_vegetables_nuts_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Ingredients
    ingredients_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ingredients_list: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)

    # Serving info
    serving_size: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    serving_quantity: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Metadata
    last_fetched_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    scores: Mapped[list["ProductScore"]] = relationship(
        "ProductScore", back_populates="product", cascade="all, delete-orphan"
    )
    allergens: Mapped[list["ProductAllergen"]] = relationship(
        "ProductAllergen", back_populates="product", cascade="all, delete-orphan"
    )
    additives: Mapped[list["ProductAdditive"]] = relationship(
        "ProductAdditive", back_populates="product", cascade="all, delete-orphan"
    )
    payloads: Mapped[list["ExternalAPIPayload"]] = relationship(
        "ExternalAPIPayload", back_populates="product", cascade="all, delete-orphan"
    )

    @property
    def current_score(self) -> Optional["ProductScore"]:
        """Get the current (latest) score."""
        for score in self.scores:
            if score.is_current:
                return score
        return None

    def __repr__(self) -> str:
        return f"<Product {self.barcode}: {self.name}>"


class ProductScore(Base, TimestampMixin):
    """Product Nutri-Score."""

    __tablename__ = "product_scores"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Score
    nutri_score_grade: Mapped[str] = mapped_column(String(1), nullable=False)
    nutri_score_value: Mapped[int] = mapped_column(Integer, nullable=False)

    # Breakdown
    negative_points: Mapped[int] = mapped_column(Integer, nullable=False)
    positive_points: Mapped[int] = mapped_column(Integer, nullable=False)

    # Detailed breakdown
    energy_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    saturated_fat_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sugars_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    salt_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fvln_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fiber_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    protein_points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Metadata
    algorithm_version: Mapped[str] = mapped_column(String(20), default="2024", nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_overridden: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    override_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="scores")

    def __repr__(self) -> str:
        return f"<ProductScore {self.nutri_score_grade} ({self.nutri_score_value})>"


class ProductAllergen(Base, TimestampMixin):
    """Product allergen."""

    __tablename__ = "product_allergens"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    allergen_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    allergen_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    source: Mapped[str] = mapped_column(String(50), default="api", nullable=False)

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="allergens")

    def __repr__(self) -> str:
        return f"<ProductAllergen {self.allergen_code}>"


class ProductAdditive(Base, TimestampMixin):
    """Product additive link."""

    __tablename__ = "product_additives"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    additive_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("additives.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="additives")
    additive: Mapped["Additive"] = relationship("Additive")

    def __repr__(self) -> str:
        return f"<ProductAdditive {self.product_id} - {self.additive_id}>"


class ExternalAPIPayload(Base, TimestampMixin):
    """Raw external API payload for traceability."""

    __tablename__ = "external_api_payloads"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="payloads")

    def __repr__(self) -> str:
        return f"<ExternalAPIPayload {self.source} @ {self.fetched_at}>"


# Import for type hints
from app.persistence.models.additive import Additive
