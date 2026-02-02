"""Base adapter for external APIs."""
import asyncio
from abc import ABC, abstractmethod
from typing import Optional

import httpx
from circuitbreaker import CircuitBreaker, CircuitBreakerError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import get_settings
from app.utils.cache import cache
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class ExternalAPIAdapter(ABC):
    """Base class for external API adapters."""

    def __init__(
        self,
        base_url: str,
        source_name: str,
        timeout: int = None,
        max_retries: int = None,
    ):
        self.base_url = base_url
        self.source_name = source_name
        self.timeout = timeout or settings.external_api_timeout
        self.max_retries = max_retries or settings.external_api_retries

        # Circuit breaker
        self._circuit_breaker = CircuitBreaker(
            failure_threshold=settings.circuit_breaker_failures,
            recovery_timeout=settings.circuit_breaker_recovery_timeout,
            expected_exception=Exception,
        )

        # Rate limiting semaphore (30 requests per minute)
        self._rate_limit_semaphore = asyncio.Semaphore(30)

    @abstractmethod
    def _build_url(self, barcode: str) -> str:
        """Build the API URL for a barcode."""
        pass

    @abstractmethod
    def _parse_response(self, data: dict) -> Optional[dict]:
        """Parse the API response."""
        pass

    async def fetch(self, barcode: str) -> Optional[dict]:
        """Fetch product data by barcode."""
        # Check cache first
        cached = await cache.get_external_payload(self.source_name, barcode)
        if cached:
            logger.debug("Cache hit", source=self.source_name, barcode=barcode)
            return cached

        try:
            data = await self._fetch_with_circuit_breaker(barcode)
            if data:
                # Cache the response
                await cache.set_external_payload(self.source_name, barcode, data)
            return data
        except CircuitBreakerError:
            logger.warning(
                "Circuit breaker open",
                source=self.source_name,
                barcode=barcode,
            )
            return None
        except Exception as e:
            logger.error(
                "Failed to fetch",
                source=self.source_name,
                barcode=barcode,
                error=str(e),
            )
            return None

    async def _fetch_with_circuit_breaker(self, barcode: str) -> Optional[dict]:
        """Fetch with circuit breaker protection."""
        try:
            return self._circuit_breaker.call(
                lambda: asyncio.get_event_loop().run_until_complete(
                    self._fetch_with_retry(barcode)
                )
            )
        except CircuitBreakerError:
            raise
        except Exception:
            # For async compatibility, call directly
            return await self._fetch_with_retry(barcode)

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def _fetch_with_retry(self, barcode: str) -> Optional[dict]:
        """Fetch with retry logic."""
        async with self._rate_limit_semaphore:
            url = self._build_url(barcode)
            logger.debug("Fetching", source=self.source_name, url=url)

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                return self._parse_response(data)
