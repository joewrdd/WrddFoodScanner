"""Product schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ProductScoreResponse(BaseModel):
    """Product score response schema."""

    nutri_score_grade: str
    nutri_score_value: int
    negative_points: int
    positive_points: int
    energy_points: int
    saturated_fat_points: int
    sugars_points: int
    salt_points: int
    fvln_points: int
    fiber_points: int
    protein_points: int
    algorithm_version: str
    is_overridden: bool

    model_config = {"from_attributes": True}


class ProductAllergenResponse(BaseModel):
    """Product allergen response schema."""

    allergen_code: str
    allergen_name: Optional[str] = None
    confidence: float

    model_config = {"from_attributes": True}


class ProductAdditiveResponse(BaseModel):
    """Product additive response schema."""

    e_number: str
    name: str
    category: str
    risk_level: str

    model_config = {"from_attributes": True}


class ProductResponse(BaseModel):
    """Product response schema."""

    id: UUID
    barcode: str
    product_type: str
    name: Optional[str] = None
    brand: Optional[str] = None
    categories: Optional[str] = None
    image_url: Optional[str] = None

    # Nutrition
    energy_kcal: Optional[float] = None
    fat: Optional[float] = None
    saturated_fat: Optional[float] = None
    carbohydrates: Optional[float] = None
    sugars: Optional[float] = None
    fiber: Optional[float] = None
    protein: Optional[float] = None
    salt: Optional[float] = None

    # Ingredients
    ingredients_text: Optional[str] = None

    # Score
    score: Optional[ProductScoreResponse] = None

    # Allergens and additives
    allergens: list[ProductAllergenResponse] = []
    additives: list[ProductAdditiveResponse] = []

    # Metadata
    source: str
    is_complete: bool
    last_fetched_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ScanRequest(BaseModel):
    """Scan request schema."""

    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)


class ScanProgressUpdate(BaseModel):
    """Progress update after scan."""

    total_scans: int
    unique_scans: int
    current_streak: int
    new_milestones: list[str] = []


class ScanResponse(BaseModel):
    """Scan response schema."""

    product: ProductResponse
    is_unique_scan: bool
    progress_update: Optional[ScanProgressUpdate] = None
    allergen_alerts: list[str] = []


class ProductSearchResult(BaseModel):
    """Product search result."""

    id: UUID
    barcode: str
    name: Optional[str] = None
    brand: Optional[str] = None
    image_url: Optional[str] = None
    nutri_score_grade: Optional[str] = None

    model_config = {"from_attributes": True}


class ProductSearchResponse(BaseModel):
    """Product search response."""

    results: list[ProductSearchResult]
    total: int
    page: int
    page_size: int
