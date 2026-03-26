from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "djen",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone=settings.timezone,
    enable_utc=True,
    beat_schedule={
        "check-schedules-every-minute": {
            "task": "app.tasks.daily_monitor.check_schedules",
            "schedule": 60.0,
        },
    },
)
