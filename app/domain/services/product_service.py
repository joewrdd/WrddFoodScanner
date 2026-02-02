"""Product service."""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.adapters.external.open_food_facts import off_adapter
from app.adapters.external.dsld import dsld_adapter
from app.domain.services.scoring_service import scoring_service
from app.persistence.models.product import (
    DataSource,
    ExternalAPIPayload,
    Product,
    ProductScore,
    ProductType,
)
from app.utils.cache import cache


class ProductService:
    """Product service for fetching and managing products."""

    async def get_by_barcode(
        self,
        db: AsyncSession,
        barcode: str,
        fetch_if_missing: bool = True,
    ) -> Optional[Product]:
        """Get product by barcode, optionally fetching from external APIs."""
        # Check cache first
        cached = await cache.get_product(barcode)
        if cached:
            # Still need to get from DB for relationships
            result = await db.execute(
                select(Product)
                .options(
                    selectinload(Product.scores),
                    selectinload(Product.allergens),
                    selectinload(Product.additives),
                )
                .where(Product.barcode == barcode)
            )
            product = result.scalar_one_or_none()
            if product:
                return product

        # Check database
        result = await db.execute(
            select(Product)
            .options(
                selectinload(Product.scores),
                selectinload(Product.allergens),
                selectinload(Product.additives),
            )
            .where(Product.barcode == barcode)
        )
        product = result.scalar_one_or_none()

        if product:
            # Update cache
            await self._cache_product(product)
            return product

        if not fetch_if_missing:
            return None

        # Fetch from external APIs
        product = await self._fetch_from_external(db, barcode)
        if product:
            await self._cache_product(product)

        return product

    async def get_by_id(self, db: AsyncSession, product_id: UUID) -> Optional[Product]:
        """Get product by ID."""
        result = await db.execute(
            select(Product)
            .options(
                selectinload(Product.scores),
                selectinload(Product.allergens),
                selectinload(Product.additives),
            )
            .where(Product.id == product_id)
        )
        return result.scalar_one_or_none()

    async def search(
        self,
        db: AsyncSession,
        query: str,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Product], int]:
        """Search products by name or brand."""
        # Simple ILIKE search - can be upgraded to full-text search
        search_pattern = f"%{query}%"

        # Count query
        from sqlalchemy import func

        count_result = await db.execute(
            select(func.count(Product.id)).where(
                (Product.name.ilike(search_pattern))
                | (Product.brand.ilike(search_pattern))
            )
        )
        total = count_result.scalar() or 0

        # Results query
        result = await db.execute(
            select(Product)
            .options(selectinload(Product.scores))
            .where(
                (Product.name.ilike(search_pattern))
                | (Product.brand.ilike(search_pattern))
            )
            .order_by(Product.name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        products = list(result.scalars().all())

        return products, total

    async def refresh_product(self, db: AsyncSession, barcode: str) -> Optional[Product]:
        """Force refresh product from external API."""
        # Delete cache
        await cache.delete(f"product:{barcode}")
        await cache.delete(f"external:open_food_facts:{barcode}")
        await cache.delete(f"external:dsld:{barcode}")

        # Fetch fresh data
        product = await self._fetch_from_external(db, barcode, force=True)
        if product:
            await self._cache_product(product)

        return product

    async def _fetch_from_external(
        self,
        db: AsyncSession,
        barcode: str,
        force: bool = False,
    ) -> Optional[Product]:
        """Fetch product from external APIs."""
        # Try Open Food Facts first (for food products)
        off_data = await off_adapter.fetch(barcode)
        if off_data:
            product = await self._create_from_off(db, barcode, off_data)
            return product

        # Try DSLD for supplements
        dsld_data = await dsld_adapter.fetch(barcode)
        if dsld_data:
            product = await self._create_from_dsld(db, barcode, dsld_data)
            return product

        return None

    async def _create_from_off(
        self,
        db: AsyncSession,
        barcode: str,
        data: dict,
    ) -> Product:
        """Create product from Open Food Facts data."""
        product_data = data.get("product", {})

        # Determine product type
        categories = product_data.get("categories", "")
        product_type = ProductType.FOOD.value
        if "beverage" in categories.lower() or "drink" in categories.lower():
            product_type = ProductType.BEVERAGE.value

        # Check if product exists
        result = await db.execute(select(Product).where(Product.barcode == barcode))
        existing = result.scalar_one_or_none()

        if existing:
            product = existing
        else:
            product = Product(barcode=barcode)
            db.add(product)

        # Update product fields
        product.name = product_data.get("product_name")
        product.brand = product_data.get("brands")
        product.categories = categories
        product.product_type = product_type
        product.source = DataSource.OPEN_FOOD_FACTS.value
        product.image_url = product_data.get("image_url")

        # Nutrition
        nutriments = product_data.get("nutriments", {})
        product.energy_kcal = nutriments.get("energy-kcal_100g")
        product.energy_kj = nutriments.get("energy-kj_100g") or nutriments.get("energy_100g")
        product.fat = nutriments.get("fat_100g")
        product.saturated_fat = nutriments.get("saturated-fat_100g")
        product.carbohydrates = nutriments.get("carbohydrates_100g")
        product.sugars = nutriments.get("sugars_100g")
        product.fiber = nutriments.get("fiber_100g")
        product.protein = nutriments.get("proteins_100g")
        product.salt = nutriments.get("salt_100g")
        product.sodium = nutriments.get("sodium_100g")
        product.fruits_vegetables_nuts_percent = nutriments.get(
            "fruits-vegetables-nuts-estimate-from-ingredients_100g"
        )

        # Ingredients
        product.ingredients_text = product_data.get("ingredients_text")

        # Serving
        product.serving_size = product_data.get("serving_size")
        product.serving_quantity = product_data.get("serving_quantity")

        product.last_fetched_at = datetime.now(timezone.utc)
        product.is_complete = bool(product.name and product.energy_kj)

        await db.flush()

        # Store raw payload
        payload = ExternalAPIPayload(
            product_id=product.id,
            source=DataSource.OPEN_FOOD_FACTS.value,
            payload=data,
        )
        db.add(payload)

        # Calculate Nutri-Score
        await self._calculate_and_store_score(db, product)

        # Process allergens from data
        await self._process_allergens(db, product, product_data.get("allergens_tags", []))

        await db.flush()

        return product

    async def _create_from_dsld(
        self,
        db: AsyncSession,
        barcode: str,
        data: dict,
    ) -> Product:
        """Create product from DSLD data."""
        products_list = data.get("products", [])
        if not products_list:
            return None

        product_data = products_list[0]

        # Check if product exists
        result = await db.execute(select(Product).where(Product.barcode == barcode))
        existing = result.scalar_one_or_none()

        if existing:
            product = existing
        else:
            product = Product(barcode=barcode)
            db.add(product)

        product.name = product_data.get("Product_Name")
        product.brand = product_data.get("Brand_Name")
        product.product_type = ProductType.SUPPLEMENT.value
        product.source = DataSource.DSLD.value

        product.last_fetched_at = datetime.now(timezone.utc)
        product.is_complete = bool(product.name)

        await db.flush()

        # Store raw payload
        payload = ExternalAPIPayload(
            product_id=product.id,
            source=DataSource.DSLD.value,
            payload=data,
        )
        db.add(payload)

        await db.flush()

        return product

    async def _calculate_and_store_score(
        self,
        db: AsyncSession,
        product: Product,
    ) -> Optional[ProductScore]:
        """Calculate and store Nutri-Score."""
        breakdown = scoring_service.calculate(product)
        if not breakdown:
            return None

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

        return score

    async def _process_allergens(
        self,
        db: AsyncSession,
        product: Product,
        allergen_tags: list[str],
    ) -> None:
        """Process allergen tags from external data."""
        from app.persistence.models.product import ProductAllergen

        # Clear existing allergens from this source
        for allergen in product.allergens[:]:
            if allergen.source == "api":
                await db.delete(allergen)

        # Add new allergens
        for tag in allergen_tags:
            # Parse tag like "en:gluten" or "en:milk"
            code = tag.split(":")[-1] if ":" in tag else tag
            allergen = ProductAllergen(
                product_id=product.id,
                allergen_code=code,
                allergen_name=code.replace("-", " ").title(),
                source="api",
            )
            db.add(allergen)

    async def _cache_product(self, product: Product) -> None:
        """Cache product data."""
        data = {
            "id": str(product.id),
            "barcode": product.barcode,
            "name": product.name,
            "brand": product.brand,
            "product_type": product.product_type,
            "source": product.source,
        }
        await cache.set_product(product.barcode, data)


# Singleton instance
product_service = ProductService()
