"""DSLD (Dietary Supplement Label Database) API adapter."""
from typing import Optional

from app.adapters.external.base import ExternalAPIAdapter
from app.config import get_settings

settings = get_settings()


class DSLDAdapter(ExternalAPIAdapter):
    """Adapter for DSLD API (supplements)."""

    def __init__(self):
        super().__init__(
            base_url=settings.dsld_api_url,
            source_name="dsld",
        )

    def _build_url(self, barcode: str) -> str:
        """Build the API URL for a barcode."""
        return f"{self.base_url}/browse-products?upc={barcode}"

    def _parse_response(self, data: dict) -> Optional[dict]:
        """Parse the API response."""
        products = data.get("products", [])
        if not products:
            return None

        return data


# Singleton instance
dsld_adapter = DSLDAdapter()
