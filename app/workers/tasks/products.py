"""Product-related Celery tasks."""
import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.adapters.external.open_food_facts import off_adapter
from app.adapters.storage.s3 import s3_storage
from app.domain.services.product_service import product_service
from app.persistence.database import get_db_context
from app.persistence.models.product import Product
from app.utils.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(bind=True, max_retries=3)
def fetch_from_external_api(self, barcode: str):
    """Fetch product from external API."""
    try:
        asyncio.run(_fetch_product(barcode))
    except Exception as e:
        logger.error("Failed to fetch product", barcode=barcode, error=str(e))
        raise self.retry(exc=e, countdown=60)


async def _fetch_product(barcode: str):
    """Async fetch product."""
    async with get_db_context() as db:
        product = await product_service.get_by_barcode(db, barcode, fetch_if_missing=True)
        if product:
            logger.info("Fetched product", barcode=barcode, name=product.name)
        else:
            logger.warning("Product not found", barcode=barcode)


@celery_app.task(bind=True, max_retries=3)
def calculate_product_score(self, product_id: str):
    """Calculate Nutri-Score for a product."""
    try:
        asyncio.run(_calculate_score(product_id))
    except Exception as e:
        logger.error("Failed to calculate score", product_id=product_id, error=str(e))
        raise self.retry(exc=e, countdown=60)


async def _calculate_score(product_id: str):
    """Async calculate score."""
    from uuid import UUID
    from app.domain.services.scoring_service import scoring_service
    from app.persistence.models.product import ProductScore

    async with get_db_context() as db:
        result = await db.execute(
            select(Product).where(Product.id == UUID(product_id))
        )
        product = result.scalar_one_or_none()

        if not product:
            logger.warning("Product not found", product_id=product_id)
            return

        breakdown = scoring_service.calculate(product)
        if not breakdown:
            logger.warning("Could not calculate score", product_id=product_id)
            return

        # Mark old scores as not current
        for old_score in product.scores:
            old_score.is_current = False

        # Create new score
        score = ProductScore(
            product_id=product.id,
            nutri_score_grade=breakdown.grade.value,
            nutri_score_value=breakdown.score,
            negative_points=breakdown.negative_points,
            positive_points=breakdown.positive_points,
            energy_points=breakdown.energy_points,
            saturated_fat_points=breakdown.saturated_fat_points,
            sugars_points=breakdown.sugars_points,
            salt_points=breakdown.salt_points,
            fvln_points=breakdown.fvln_points,
            fiber_points=breakdown.fiber_points,
            protein_points=breakdown.protein_points,
            algorithm_version=breakdown.algorithm_version,
            is_current=True,
        )
        db.add(score)

        logger.info("Calculated score", product_id=product_id, grade=breakdown.grade.value)


@celery_app.task(bind=True, max_retries=3)
def cache_product_image(self, product_id: str, image_url: str):
    """Download and cache product image to S3."""
    try:
        asyncio.run(_cache_image(product_id, image_url))
    except Exception as e:
        logger.error("Failed to cache image", product_id=product_id, error=str(e))
        raise self.retry(exc=e, countdown=120)


async def _cache_image(product_id: str, image_url: str):
    """Async cache image."""
    import httpx
    from uuid import UUID

    # Download image
    async with httpx.AsyncClient() as client:
        response = await client.get(image_url, timeout=30)
        response.raise_for_status()
        content = response.content
        content_type = response.headers.get("content-type", "image/jpeg")

    # Determine extension
    ext = "jpg"
    if "png" in content_type:
        ext = "png"
    elif "webp" in content_type:
        ext = "webp"

    # Upload to S3
    key = f"products/{product_id}.{ext}"
    cached_url = await s3_storage.upload_file(content, key, content_type)

    if cached_url:
        # Update product
        async with get_db_context() as db:
            result = await db.execute(
                select(Product).where(Product.id == UUID(product_id))
            )
            product = result.scalar_one_or_none()
            if product:
                product.image_cached_url = cached_url
                logger.info("Cached image", product_id=product_id, url=cached_url)


@celery_app.task
def refresh_stale_products():
    """Refresh products that haven't been updated in 30 days."""
    asyncio.run(_refresh_stale())


async def _refresh_stale():
    """Async refresh stale products."""
    threshold = datetime.now(timezone.utc) - timedelta(days=30)

    async with get_db_context() as db:
        result = await db.execute(
            select(Product)
            .where(Product.last_fetched_at < threshold)
            .limit(100)  # Process in batches
        )
        products = list(result.scalars().all())

        for product in products:
            try:
                await product_service.refresh_product(db, product.barcode)
                logger.info("Refreshed stale product", barcode=product.barcode)
            except Exception as e:
                logger.error("Failed to refresh product", barcode=product.barcode, error=str(e))

        logger.info("Refresh stale products completed", count=len(products))
