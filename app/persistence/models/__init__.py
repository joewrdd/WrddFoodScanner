"""SQLAlchemy models."""
from app.persistence.models.base import Base
from app.persistence.models.user import User, UserAllergen, UserSession
from app.persistence.models.product import (
    Product,
    ProductScore,
    ProductAllergen,
    ProductAdditive,
    ExternalAPIPayload,
)
from app.persistence.models.additive import Additive
from app.persistence.models.scan import ScanEvent, Favorite
from app.persistence.models.avatar import Skin, Milestone, UserSkin, UserProgress, UserMilestone
from app.persistence.models.audit import AdminAuditLog

__all__ = [
    "Base",
    "User",
    "UserAllergen",
    "UserSession",
    "Product",
    "ProductScore",
    "ProductAllergen",
    "ProductAdditive",
    "ExternalAPIPayload",
    "Additive",
    "ScanEvent",
    "Favorite",
    "Skin",
    "Milestone",
    "UserSkin",
    "UserProgress",
    "UserMilestone",
    "AdminAuditLog",
]
