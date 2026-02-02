"""History and favorites endpoints."""
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import joinedload

from app.api.deps import CurrentUser, DbSession
from app.domain.services.product_service import product_service
from app.persistence.models.product import Product
from app.persistence.models.scan import Favorite, ScanEvent
from app.schemas.history import (
    AddFavoriteRequest,
    FavoriteItem,
    FavoritesResponse,
    ScanHistoryItem,
    ScanHistoryResponse,
)

router = APIRouter(tags=["History & Favorites"])


@router.get("/history", response_model=ScanHistoryResponse)
async def get_history(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """Get user's scan history."""
    # Count query
    count_result = await db.execute(
        select(func.count(ScanEvent.id)).where(ScanEvent.user_id == current_user.id)
    )
    total = count_result.scalar() or 0

    # Results query
    result = await db.execute(
        select(ScanEvent)
        .options(joinedload(ScanEvent.product))
        .where(ScanEvent.user_id == current_user.id)
        .order_by(ScanEvent.scanned_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    scans = list(result.scalars().unique().all())

    items = []
    for scan in scans:
        product = scan.product
        snapshot = scan.product_snapshot or {}

        items.append(
            ScanHistoryItem(
                id=scan.id,
                barcode=scan.barcode,
                product_name=snapshot.get("name") or (product.name if product else None),
                brand=snapshot.get("brand") or (product.brand if product else None),
                image_url=product.image_url if product else None,
                nutri_score_grade=snapshot.get("nutri_score")
                or (product.current_score.nutri_score_grade if product and product.current_score else None),
                scanned_at=scan.scanned_at,
                allergen_alerts=scan.allergen_alerts or [],
            )
        )

    return ScanHistoryResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.delete("/history/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_history_item(
    scan_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    """Delete a scan from history."""
    result = await db.execute(
        select(ScanEvent).where(
            ScanEvent.id == scan_id,
            ScanEvent.user_id == current_user.id,
        )
    )
    scan = result.scalar_one_or_none()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found",
        )

    await db.delete(scan)


@router.get("/favorites", response_model=FavoritesResponse)
async def get_favorites(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """Get user's favorites."""
    # Count query
    count_result = await db.execute(
        select(func.count(Favorite.id)).where(Favorite.user_id == current_user.id)
    )
    total = count_result.scalar() or 0

    # Results query
    result = await db.execute(
        select(Favorite)
        .options(joinedload(Favorite.product))
        .where(Favorite.user_id == current_user.id)
        .order_by(Favorite.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    favorites = list(result.scalars().unique().all())

    items = []
    for fav in favorites:
        product = fav.product
        items.append(
            FavoriteItem(
                id=fav.id,
                product_id=fav.product_id,
                barcode=product.barcode,
                product_name=product.name,
                brand=product.brand,
                image_url=product.image_url,
                nutri_score_grade=product.current_score.nutri_score_grade
                if product.current_score
                else None,
                notes=fav.notes,
                created_at=fav.created_at,
            )
        )

    return FavoritesResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/favorites", response_model=FavoriteItem, status_code=status.HTTP_201_CREATED)
async def add_favorite(
    request: AddFavoriteRequest,
    current_user: CurrentUser,
    db: DbSession,
):
    """Add a product to favorites."""
    # Get product
    product = await product_service.get_by_barcode(db, request.barcode, fetch_if_missing=False)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    # Check if already favorited
    result = await db.execute(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.product_id == product.id,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Product already in favorites",
        )

    # Create favorite
    favorite = Favorite(
        user_id=current_user.id,
        product_id=product.id,
        notes=request.notes,
    )
    db.add(favorite)
    await db.flush()

    return FavoriteItem(
        id=favorite.id,
        product_id=product.id,
        barcode=product.barcode,
        product_name=product.name,
        brand=product.brand,
        image_url=product.image_url,
        nutri_score_grade=product.current_score.nutri_score_grade
        if product.current_score
        else None,
        notes=favorite.notes,
        created_at=favorite.created_at,
    )


@router.delete("/favorites/{favorite_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_favorite(
    favorite_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
):
    """Remove a product from favorites."""
    result = await db.execute(
        select(Favorite).where(
            Favorite.id == favorite_id,
            Favorite.user_id == current_user.id,
        )
    )
    favorite = result.scalar_one_or_none()

    if not favorite:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Favorite not found",
        )

    await db.delete(favorite)
