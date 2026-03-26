"""Celery task for executing client searches."""

import asyncio
import logging
from datetime import date

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.scrape_task.execute_client_search", bind=True, max_retries=3)
def execute_client_search(self, client_id: str, target_date: str | None = None):
    """Execute a full search for a client. Called by scheduler or manually."""
    try:
        asyncio.run(_run_search(client_id, target_date))
    except Exception as exc:
        logger.error(f"Search failed for client {client_id}: {exc}")
        self.retry(exc=exc, countdown=60 * (self.request.retries + 1))


async def _run_search(client_id: str, target_date_str: str | None):
    import uuid

    from sqlalchemy import select

    from app.database import async_session
    from app.models.client import Client
    from app.models.monitored_item import ItemType, MonitoredItem
    from app.models.send_log import EmailStatus, JobType, SendLog
    from app.services.email_service import send_report_email
    from app.services.search_service import run_daily_search_for_client
    from app.services.xlsx_service import generate_xlsx

    target = date.fromisoformat(target_date_str) if target_date_str else date.today()

    async with async_session() as db:
        client = await db.get(Client, uuid.UUID(client_id))
        if not client:
            logger.error(f"Client {client_id} not found")
            return

        result = await db.execute(
            select(MonitoredItem).where(
                MonitoredItem.client_id == client.id,
                MonitoredItem.is_active.is_(True),
            )
        )
        items = result.scalars().all()

        processos = [i.value for i in items if i.item_type == ItemType.PROCESSO]
        termos = [i.value for i in items if i.item_type == ItemType.TERMO]
        pessoas = [i.value for i in items if i.item_type == ItemType.PESSOA]

        logger.info(
            f"Running search for '{client.name}': "
            f"{len(processos)} processos, {len(termos)} termos, {len(pessoas)} pessoas"
        )

        matches = await run_daily_search_for_client(
            processos=processos,
            termos=termos,
            pessoas=pessoas,
            target_date=target,
        )

        filename, file_bytes = generate_xlsx(matches, client.name, target)

        subject = f"DJEN - Monitoramento {target.isoformat()} - {len(matches)} resultados"
        body = (
            f"Relatorio DJEN para {client.name}\n"
            f"Data: {target.isoformat()}\n"
            f"Total de comunicacoes encontradas: {len(matches)}\n\n"
            f"Arquivo XLSX em anexo."
        )
        email_sent = await send_report_email(
            to_email=client.email,
            subject=subject,
            body=body,
            xlsx_filename=filename,
            xlsx_bytes=file_bytes,
        )

        log = SendLog(
            client_id=client.id,
            job_type=JobType.DAILY,
            date_range_start=target,
            date_range_end=target,
            total_rows=len(matches),
            items_matched=len({m["matched_item"] for m in matches}),
            email_sent_to=client.email,
            email_status=EmailStatus.SENT if email_sent else EmailStatus.FAILED,
            xlsx_filename=filename,
        )
        db.add(log)
        await db.commit()

        logger.info(f"Search complete for '{client.name}': {len(matches)} matches, email={'sent' if email_sent else 'failed'}")
