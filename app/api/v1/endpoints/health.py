"""Health check endpoints."""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import text

from app.persistence.database import async_session_maker
from app.utils.cache import cache

router = APIRouter(prefix="/health", tags=["Health"])


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str


class ReadinessResponse(BaseModel):
    """Readiness check response."""

    status: str
    database: str
    redis: str


@router.get("", response_model=HealthResponse)
async def health():
    """Basic health check."""
    from app.config import get_settings

    settings = get_settings()
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
    )


@router.get("/ready", response_model=ReadinessResponse)
async def readiness():
    """Readiness check - verifies database and Redis connections."""
    db_status = "healthy"
    redis_status = "healthy"

    # Check database
    try:
        async with async_session_maker() as session:
            await session.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    # Check Redis
    try:
        healthy = await cache.health_check()
        if not healthy:
            redis_status = "unhealthy: ping failed"
    except Exception as e:
        redis_status = f"unhealthy: {str(e)}"

    overall_status = "healthy"
    if "unhealthy" in db_status or "unhealthy" in redis_status:
        overall_status = "degraded"

    if overall_status != "healthy":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ReadinessResponse(
                status=overall_status,
                database=db_status,
                redis=redis_status,
            ).model_dump(),
        )

    return ReadinessResponse(
        status=overall_status,
        database=db_status,
        redis=redis_status,
    )


@router.get("/live")
async def liveness():
    """Liveness check - basic process alive check."""
    return {"status": "alive"}
