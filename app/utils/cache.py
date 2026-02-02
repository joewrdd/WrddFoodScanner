"""Redis caching utilities."""
import json
from typing import Any, Optional

import redis.asyncio as redis

from app.config import get_settings

settings = get_settings()


class RedisCache:
    """Redis cache client."""

    def __init__(self):
        self._redis: Optional[redis.Redis] = None

    async def connect(self) -> None:
        """Connect to Redis."""
        self._redis = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )

    async def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self._redis:
            await self._redis.close()

    @property
    def client(self) -> redis.Redis:
        """Get Redis client."""
        if not self._redis:
            raise RuntimeError("Redis not connected")
        return self._redis

    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        value = await self.client.get(key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> None:
        """Set value in cache."""
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        await self.client.set(key, value, ex=ttl)

    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        await self.client.delete(key)

    async def exists(self, key: str) -> bool:
        """Check if key exists."""
        return await self.client.exists(key) > 0

    async def incr(self, key: str) -> int:
        """Increment counter."""
        return await self.client.incr(key)

    async def expire(self, key: str, ttl: int) -> None:
        """Set expiration on key."""
        await self.client.expire(key, ttl)

    async def ttl(self, key: str) -> int:
        """Get TTL of key."""
        return await self.client.ttl(key)

    # Product cache helpers
    async def get_product(self, barcode: str) -> Optional[dict]:
        """Get product from cache."""
        return await self.get(f"product:{barcode}")

    async def set_product(self, barcode: str, data: dict) -> None:
        """Set product in cache."""
        await self.set(f"product:{barcode}", data, ttl=settings.cache_product_ttl)

    async def get_external_payload(self, source: str, barcode: str) -> Optional[dict]:
        """Get external API payload from cache."""
        return await self.get(f"external:{source}:{barcode}")

    async def set_external_payload(self, source: str, barcode: str, data: dict) -> None:
        """Set external API payload in cache."""
        await self.set(f"external:{source}:{barcode}", data, ttl=settings.cache_external_ttl)

    # User progress cache helpers
    async def get_progress(self, user_id: str) -> Optional[dict]:
        """Get user progress from cache."""
        return await self.get(f"progress:{user_id}")

    async def set_progress(self, user_id: str, data: dict) -> None:
        """Set user progress in cache."""
        await self.set(f"progress:{user_id}", data, ttl=settings.cache_progress_ttl)

    async def delete_progress(self, user_id: str) -> None:
        """Invalidate user progress cache."""
        await self.delete(f"progress:{user_id}")

    # Rate limiting helpers
    async def check_rate_limit(
        self,
        key: str,
        limit: int,
        window: int = 60,
    ) -> tuple[bool, int]:
        """Check rate limit. Returns (allowed, remaining)."""
        current = await self.client.get(key)
        if current is None:
            await self.client.setex(key, window, 1)
            return True, limit - 1

        count = int(current)
        if count >= limit:
            return False, 0

        await self.client.incr(key)
        return True, limit - count - 1

    async def health_check(self) -> bool:
        """Check Redis health."""
        try:
            await self.client.ping()
            return True
        except Exception:
            return False


# Global cache instance
cache = RedisCache()


async def get_cache() -> RedisCache:
    """Get cache instance."""
    return cache
