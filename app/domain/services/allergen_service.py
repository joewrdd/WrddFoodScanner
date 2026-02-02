"""Allergen detection service."""
import re
from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models.product import Product
from app.persistence.models.user import AllergenSeverity, User, UserAllergen


# Common allergens and their alternative names/keywords
ALLERGEN_KEYWORDS = {
    "gluten": [
        "wheat", "barley", "rye", "oats", "spelt", "kamut", "triticale",
        "flour", "bread", "pasta", "cereal", "malt", "couscous",
    ],
    "milk": [
        "dairy", "lactose", "cream", "butter", "cheese", "yogurt", "whey",
        "casein", "lactalbumin", "ghee", "milk powder", "skimmed milk",
    ],
    "eggs": [
        "egg", "albumin", "globulin", "lysozyme", "mayonnaise", "meringue",
        "ovalbumin", "ovomucin", "ovomucoid", "ovovitellin",
    ],
    "fish": [
        "fish", "cod", "salmon", "tuna", "anchovy", "sardine", "bass",
        "catfish", "flounder", "haddock", "halibut", "herring", "mackerel",
        "perch", "pike", "pollock", "snapper", "sole", "swordfish", "tilapia",
        "trout", "fish sauce", "fish oil",
    ],
    "crustaceans": [
        "crab", "lobster", "shrimp", "prawn", "crayfish", "langoustine",
        "scampi", "shellfish",
    ],
    "molluscs": [
        "mussel", "oyster", "clam", "scallop", "squid", "octopus", "snail",
        "escargot", "abalone",
    ],
    "peanuts": [
        "peanut", "groundnut", "arachis", "beer nuts", "monkey nuts",
    ],
    "tree_nuts": [
        "almond", "cashew", "walnut", "pecan", "pistachio", "hazelnut",
        "macadamia", "brazil nut", "chestnut", "pine nut", "praline",
        "marzipan", "nougat", "gianduja",
    ],
    "soy": [
        "soy", "soya", "soybean", "edamame", "tofu", "tempeh", "miso",
        "soy sauce", "soy lecithin", "soy protein",
    ],
    "celery": [
        "celery", "celeriac", "celery salt", "celery seed",
    ],
    "mustard": [
        "mustard", "mustard seed", "mustard powder", "mustard oil",
    ],
    "sesame": [
        "sesame", "tahini", "halvah", "hummus", "sesame oil", "sesame seed",
    ],
    "sulphites": [
        "sulphite", "sulfite", "sulphur dioxide", "sulfur dioxide",
        "metabisulphite", "metabisulfite",
    ],
    "lupin": [
        "lupin", "lupine", "lupini",
    ],
}


class AllergenService:
    """Service for allergen detection and management."""

    def detect_allergens(
        self,
        ingredients_text: Optional[str],
        allergen_tags: Optional[list[str]] = None,
    ) -> list[dict]:
        """Detect allergens in ingredients text."""
        detected = []

        if allergen_tags:
            for tag in allergen_tags:
                code = tag.split(":")[-1] if ":" in tag else tag
                detected.append({
                    "allergen_code": code,
                    "allergen_name": code.replace("-", " ").replace("_", " ").title(),
                    "confidence": 1.0,
                    "source": "tag",
                })

        if ingredients_text:
            text_lower = ingredients_text.lower()
            for allergen_code, keywords in ALLERGEN_KEYWORDS.items():
                # Skip if already detected via tags
                if any(d["allergen_code"] == allergen_code for d in detected):
                    continue

                for keyword in keywords:
                    # Use word boundary matching
                    pattern = r'\b' + re.escape(keyword) + r'\b'
                    if re.search(pattern, text_lower):
                        detected.append({
                            "allergen_code": allergen_code,
                            "allergen_name": allergen_code.replace("_", " ").title(),
                            "confidence": 0.8,
                            "source": "ingredients",
                        })
                        break

        return detected

    async def get_user_allergens(
        self,
        db: AsyncSession,
        user: User,
    ) -> list[UserAllergen]:
        """Get user's allergen preferences."""
        result = await db.execute(
            select(UserAllergen).where(UserAllergen.user_id == user.id)
        )
        return list(result.scalars().all())

    async def update_user_allergens(
        self,
        db: AsyncSession,
        user: User,
        allergens: list[dict],
    ) -> list[UserAllergen]:
        """Update user's allergen preferences."""
        # Delete existing
        await db.execute(
            delete(UserAllergen).where(UserAllergen.user_id == user.id)
        )

        # Add new
        user_allergens = []
        for allergen_data in allergens:
            allergen = UserAllergen(
                user_id=user.id,
                allergen_code=allergen_data["allergen_code"],
                severity=allergen_data.get("severity", AllergenSeverity.MODERATE.value),
            )
            db.add(allergen)
            user_allergens.append(allergen)

        await db.flush()
        return user_allergens

    def check_allergen_alerts(
        self,
        product: Product,
        user_allergens: list[UserAllergen],
    ) -> list[dict]:
        """Check product against user's allergen preferences."""
        if not user_allergens:
            return []

        alerts = []
        user_allergen_codes = {ua.allergen_code for ua in user_allergens}
        user_allergen_severity = {ua.allergen_code: ua.severity for ua in user_allergens}

        for product_allergen in product.allergens:
            if product_allergen.allergen_code in user_allergen_codes:
                alerts.append({
                    "allergen_code": product_allergen.allergen_code,
                    "allergen_name": product_allergen.allergen_name,
                    "severity": user_allergen_severity[product_allergen.allergen_code],
                    "confidence": product_allergen.confidence,
                })

        return alerts


# Singleton instance
allergen_service = AllergenService()
