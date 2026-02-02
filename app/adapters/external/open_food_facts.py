"""Open Food Facts API adapter."""
from typing import Optional

from app.adapters.external.base import ExternalAPIAdapter
from app.config import get_settings

settings = get_settings()


class OpenFoodFactsAdapter(ExternalAPIAdapter):
    """Adapter for Open Food Facts API."""

    def __init__(self):
        super().__init__(
            base_url=settings.open_food_facts_url,
            source_name="open_food_facts",
        )

    def _build_url(self, barcode: str) -> str:
        """Build the API URL for a barcode."""
        return f"{self.base_url}/product/{barcode}.json"

    def _parse_response(self, data: dict) -> Optional[dict]:
        """Parse the API response."""
        # Check if product was found
        if data.get("status") != 1:
            return None

        product = data.get("product", {})
        if not product:
            return None

        return data


# Singleton instance
off_adapter = OpenFoodFactsAdapter()
