"""History and favorites schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ScanHistoryItem(BaseModel):
    """Scan history item schema."""

    id: UUID
    barcode: str
    product_name: Optional[str] = None
    brand: Optional[str] = None
    image_url: Optional[str] = None
    nutri_score_grade: Optional[str] = None
    scanned_at: datetime
    allergen_alerts: list[str] = []

    model_config = {"from_attributes": True}


class ScanHistoryResponse(BaseModel):
    """Scan history response."""

    items: list[ScanHistoryItem]
    total: int
    page: int
    page_size: int


class FavoriteItem(BaseModel):
    """Favorite item schema."""

    id: UUID
    product_id: UUID
    barcode: str
    product_name: Optional[str] = None
    brand: Optional[str] = None
    image_url: Optional[str] = None
    nutri_score_grade: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class FavoritesResponse(BaseModel):
    """Favorites response."""

    items: list[FavoriteItem]
    total: int
    page: int
    page_size: int


class AddFavoriteRequest(BaseModel):
    """Add favorite request schema."""

    barcode: str
    notes: Optional[str] = None
