"""Daily monitoring task - checks client schedules and triggers searches."""

import asyncio
import logging
from datetime import datetime

from croniter import croniter

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.daily_monitor.check_schedules")
def check_schedules():
    """
    Runs every minute via Celery Beat.
    Checks which clients have active schedules matching the current time,
    and dispatches search tasks for them.
    """
    from app.tasks.scrape_task import execute_client_search

    asyncio.run(_check_and_dispatch())


async def _check_and_dispatch():
    from sqlalchemy import select

    from app.database import async_session
    from app.models.client import Client
    from app.models.schedule import Schedule

    now = datetime.now()

    async with async_session() as db:
        result = await db.execute(
            select(Schedule, Client)
            .join(Client, Schedule.client_id == Client.id)
            .where(Schedule.is_active.is_(True), Client.is_active.is_(True))
        )

        for schedule, client in result.all():
            cron = croniter(schedule.cron_expression, now - __import__("datetime").timedelta(minutes=1))
            next_run = cron.get_next(datetime)

            # If next_run falls within the current minute window, trigger
            if abs((next_run - now).total_seconds()) < 60:
                logger.info(f"Triggering search for client '{client.name}' (schedule: {schedule.cron_expression})")
                from app.tasks.scrape_task import execute_client_search
                execute_client_search.delay(str(client.id))
