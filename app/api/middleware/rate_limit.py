"""Rate limiting middleware."""
from typing import Callable, Optional

from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.config import get_settings
from app.utils.cache import cache

settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware using Redis token bucket."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health endpoints
        if request.url.path.startswith("/api/v1/health"):
            return await call_next(request)

        # Get user identifier
        user_id = self._get_user_id(request)
        is_guest = user_id.startswith("guest:") or user_id.startswith("ip:")

        # Determine rate limit
        if "/scan" in request.url.path:
            limit = settings.rate_limit_scan
        elif is_guest:
            limit = settings.rate_limit_guest
        else:
            limit = settings.rate_limit_authenticated

        # Check rate limit
        key = f"ratelimit:{user_id}:{request.url.path}"
        allowed, remaining = await cache.check_rate_limit(key, limit, window=60)

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
                headers={"Retry-After": "60"},
            )

        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)

        return response

    def _get_user_id(self, request: Request) -> str:
        """Extract user identifier from request."""
        # Try to get from auth header (will be set by auth dependency)
        if hasattr(request.state, "user_id"):
            return str(request.state.user_id)

        # Try to get from authorization header
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            # We'll use the token hash as identifier
            token = auth[7:]
            return f"token:{hash(token) % 1000000}"

        # Fallback to IP
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"
