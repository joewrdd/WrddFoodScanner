"""Search endpoint."""
from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession
from app.domain.services.product_service import product_service
from app.schemas.product import ProductSearchResponse, ProductSearchResult

router = APIRouter(tags=["Search"])


@router.get("/search", response_model=ProductSearchResponse)
async def search_products(
    current_user: CurrentUser,
    db: DbSession,
    q: str = Query(..., min_length=2, max_length=100, description="Search query"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    """Search products by name or brand."""
    products, total = await product_service.search(
        db=db,
        query=q,
        page=page,
        page_size=page_size,
    )

    results = []
    for product in products:
        results.append(
            ProductSearchResult(
                id=product.id,
                barcode=product.barcode,
                name=product.name,
                brand=product.brand,
                image_url=product.image_url,
                nutri_score_grade=product.current_score.nutri_score_grade
                if product.current_score
                else None,
            )
        )

    return ProductSearchResponse(
        results=results,
        total=total,
        page=page,
        page_size=page_size,
    )
