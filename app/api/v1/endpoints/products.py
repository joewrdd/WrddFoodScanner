"""Product endpoints."""
from typing import Optional

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession, check_guest_scan_limit
from app.config import get_settings
from app.domain.services.allergen_service import allergen_service
from app.domain.services.avatar_service import avatar_service
from app.domain.services.product_service import product_service
from app.persistence.models.scan import ScanEvent
from app.schemas.product import (
    ProductAdditiveResponse,
    ProductAllergenResponse,
    ProductResponse,
    ProductScoreResponse,
    ScanProgressUpdate,
    ScanRequest,
    ScanResponse,
)

settings = get_settings()
router = APIRouter(prefix="/products", tags=["Products"])


def _build_product_response(product) -> ProductResponse:
    """Build product response from model."""
    score = None
    if product.current_score:
        score = ProductScoreResponse.model_validate(product.current_score)

    allergens = [
        ProductAllergenResponse.model_validate(a) for a in product.allergens
    ]

    additives = []
    for pa in product.additives:
        if pa.additive:
            additives.append(
                ProductAdditiveResponse(
                    e_number=pa.additive.e_number,
                    name=pa.additive.name,
                    category=pa.additive.category,
                    risk_level=pa.additive.risk_level,
                )
            )

    return ProductResponse(
        id=product.id,
        barcode=product.barcode,
        product_type=product.product_type,
        name=product.name,
        brand=product.brand,
        categories=product.categories,
        image_url=product.image_cached_url or product.image_url,
        energy_kcal=product.energy_kcal,
        fat=product.fat,
        saturated_fat=product.saturated_fat,
        carbohydrates=product.carbohydrates,
        sugars=product.sugars,
        fiber=product.fiber,
        protein=product.protein,
        salt=product.salt,
        ingredients_text=product.ingredients_text,
        score=score,
        allergens=allergens,
        additives=additives,
        source=product.source,
        is_complete=product.is_complete,
        last_fetched_at=product.last_fetched_at,
    )


@router.get("/{barcode}", response_model=ProductResponse)
async def get_product(
    barcode: str,
    current_user: CurrentUser,
    db: DbSession,
):
    """Get product by barcode. Fetches from external API if not found."""
    product = await product_service.get_by_barcode(db, barcode, fetch_if_missing=True)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    return _build_product_response(product)


@router.post("/{barcode}/scan", response_model=ScanResponse)
async def scan_product(
    barcode: str,
    request: Optional[ScanRequest],
    current_user: CurrentUser,
    db: DbSession,
):
    """Record a product scan and return product details with progress update."""
    # Check guest scan limit
    check_guest_scan_limit(current_user)

    # Get or fetch product
    product = await product_service.get_by_barcode(db, barcode, fetch_if_missing=True)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    # Record scan and update progress
    is_unique, progress, new_milestones = await avatar_service.record_scan(
        db, current_user, product
    )

    # Check allergen alerts
    user_allergens = await allergen_service.get_user_allergens(db, current_user)
    alerts = allergen_service.check_allergen_alerts(product, user_allergens)
    allergen_alert_codes = [a["allergen_code"] for a in alerts]

    # Create scan event
    scan_event = ScanEvent(
        user_id=current_user.id,
        barcode=barcode,
        product_id=product.id,
        is_unique_scan=is_unique,
        allergen_alerts=allergen_alert_codes if allergen_alert_codes else None,
        product_snapshot={
            "name": product.name,
            "brand": product.brand,
            "nutri_score": product.current_score.nutri_score_grade if product.current_score else None,
        },
        latitude=request.latitude if request else None,
        longitude=request.longitude if request else None,
    )
    db.add(scan_event)

    # Update guest scan count
    if current_user.is_guest:
        current_user.guest_scan_count += 1

    await db.flush()

    # Build response
    product_response = _build_product_response(product)

    progress_update = ScanProgressUpdate(
        total_scans=progress.total_scans,
        unique_scans=progress.unique_scans,
        current_streak=progress.current_streak,
        new_milestones=[m.code for m in new_milestones],
    )

    return ScanResponse(
        product=product_response,
        is_unique_scan=is_unique,
        progress_update=progress_update,
        allergen_alerts=allergen_alert_codes,
    )
