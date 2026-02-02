"""Celery application configuration."""
from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "wrdd_worker",
    broker=settings.celery_broker,
    backend=settings.redis_url,
    include=[
        "app.workers.tasks.products",
        "app.workers.tasks.streaks",
        "app.workers.tasks.cleanup",
    ],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes
    task_soft_time_limit=240,  # 4 minutes
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)

# Beat schedule
celery_app.conf.beat_schedule = {
    "calculate-daily-streaks": {
        "task": "app.workers.tasks.streaks.calculate_daily_streaks",
        "schedule": crontab(hour=0, minute=5),  # 00:05 UTC
    },
    "cleanup-expired-sessions": {
        "task": "app.workers.tasks.cleanup.cleanup_expired_sessions",
        "schedule": crontab(hour=2, minute=0),  # 02:00 UTC
    },
    "refresh-stale-products": {
        "task": "app.workers.tasks.products.refresh_stale_products",
        "schedule": crontab(hour=3, minute=0),  # 03:00 UTC
    },
}
