"""Cleanup tasks."""
import asyncio
from datetime import datetime, timezone

from sqlalchemy import delete

from app.persistence.database import get_db_context
from app.persistence.models.user import UserSession
from app.utils.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task
def cleanup_expired_sessions():
    """Clean up expired user sessions."""
    asyncio.run(_cleanup_sessions())


async def _cleanup_sessions():
    """Async cleanup expired sessions."""
    now = datetime.now(timezone.utc)

    async with get_db_context() as db:
        result = await db.execute(
            delete(UserSession).where(UserSession.expires_at < now)
        )
        count = result.rowcount

        logger.info("Cleaned up expired sessions", count=count)


@celery_app.task
def cleanup_old_payloads(days: int = 90):
    """Clean up old external API payloads."""
    asyncio.run(_cleanup_payloads(days))


async def _cleanup_payloads(days: int):
    """Async cleanup old payloads."""
    from datetime import timedelta
    from app.persistence.models.product import ExternalAPIPayload

    threshold = datetime.now(timezone.utc) - timedelta(days=days)

    async with get_db_context() as db:
        result = await db.execute(
            delete(ExternalAPIPayload).where(ExternalAPIPayload.fetched_at < threshold)
        )
        count = result.rowcount

        logger.info("Cleaned up old payloads", count=count, days=days)
