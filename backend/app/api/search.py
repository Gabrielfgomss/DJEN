"""Search trigger endpoints."""

import uuid
from datetime import date
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.client import Client
from app.models.monitored_item import ItemType, MonitoredItem
from app.models.send_log import EmailStatus, JobType, SendLog
from app.schemas.search import HistoricalSearchRequest, SearchResponse, SearchTriggerRequest
from app.services.email_service import send_report_email
from app.services.search_service import run_daily_search_for_client
from app.services.xlsx_service import generate_xlsx

router = APIRouter(prefix="/api/search", tags=["search"])

REPORTS_DIR = Path("reports")


async def _get_client_items(db: AsyncSession, client_id: uuid.UUID):
    """Load client and active monitored items."""
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")

    result = await db.execute(
        select(MonitoredItem).where(
            MonitoredItem.client_id == client_id,
            MonitoredItem.is_active.is_(True),
        )
    )
    items = result.scalars().all()

    processos = [i.value for i in items if i.item_type == ItemType.PROCESSO]
    termos = [i.value for i in items if i.item_type == ItemType.TERMO]
    pessoas = [i.value for i in items if i.item_type == ItemType.PESSOA]

    return client, processos, termos, pessoas


async def _execute_search(
    db: AsyncSession,
    client: Client,
    processos: list[str],
    termos: list[str],
    pessoas: list[str],
    target_date: date,
    job_type: JobType,
) -> SearchResponse:
    """Execute search, generate XLSX, send email, log result."""
    matches = await run_daily_search_for_client(
        processos=processos,
        termos=termos,
        pessoas=pessoas,
        target_date=target_date,
    )

    # Generate XLSX
    filename, file_bytes = generate_xlsx(matches, client.name, target_date)

    # Send email
    subject = f"DJEN - Monitoramento {target_date.isoformat()} - {len(matches)} resultados"
    body = (
        f"Relatorio DJEN para {client.name}\n"
        f"Data: {target_date.isoformat()}\n"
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

    # Log
    log = SendLog(
        client_id=client.id,
        job_type=job_type,
        date_range_start=target_date,
        date_range_end=target_date,
        total_rows=len(matches),
        items_matched=len({m["matched_item"] for m in matches}),
        email_sent_to=client.email,
        email_status=EmailStatus.SENT if email_sent else EmailStatus.FAILED,
        xlsx_filename=filename,
    )
    db.add(log)
    await db.commit()

    return SearchResponse(
        message=f"Search completed: {len(matches)} matches found",
        total_matches=len(matches),
        xlsx_filename=filename,
        email_sent=email_sent,
    )


@router.post("/trigger/{client_id}", response_model=SearchResponse)
async def trigger_search(
    client_id: uuid.UUID,
    data: SearchTriggerRequest,
    db: AsyncSession = Depends(get_db),
):
    """Trigger an immediate search for a client."""
    client, processos, termos, pessoas = await _get_client_items(db, client_id)
    target_date = data.target_date or date.today()

    return await _execute_search(
        db, client, processos, termos, pessoas, target_date, JobType.MANUAL
    )


@router.post("/historical", response_model=SearchResponse)
async def historical_search(
    data: HistoricalSearchRequest,
    db: AsyncSession = Depends(get_db),
):
    """Trigger a historical search for a date range."""
    client_id = uuid.UUID(data.client_id)
    client, processos, termos, pessoas = await _get_client_items(db, client_id)

    # For historical, we iterate day by day
    all_matches = []
    current = data.date_start
    while current <= data.date_end:
        matches = await run_daily_search_for_client(
            processos=processos,
            termos=termos,
            pessoas=pessoas,
            target_date=current,
        )
        all_matches.extend(matches)
        current = date.fromordinal(current.toordinal() + 1)

    # Generate XLSX for full range
    filename, file_bytes = generate_xlsx(all_matches, client.name, data.date_start)

    subject = (
        f"DJEN - Historico {data.date_start.isoformat()} a {data.date_end.isoformat()} "
        f"- {len(all_matches)} resultados"
    )
    body = (
        f"Relatorio historico DJEN para {client.name}\n"
        f"Periodo: {data.date_start.isoformat()} a {data.date_end.isoformat()}\n"
        f"Total de comunicacoes encontradas: {len(all_matches)}\n\n"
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
        job_type=JobType.HISTORICAL,
        date_range_start=data.date_start,
        date_range_end=data.date_end,
        total_rows=len(all_matches),
        items_matched=len({m["matched_item"] for m in all_matches}),
        email_sent_to=client.email,
        email_status=EmailStatus.SENT if email_sent else EmailStatus.FAILED,
        xlsx_filename=filename,
    )
    db.add(log)
    await db.commit()

    return SearchResponse(
        message=f"Historical search completed: {len(all_matches)} matches",
        total_matches=len(all_matches),
        xlsx_filename=filename,
        email_sent=email_sent,
    )


@router.get("/reports")
async def list_reports():
    """List all generated XLSX reports available for download."""
    if not REPORTS_DIR.exists():
        return []
    files = sorted(REPORTS_DIR.glob("*.xlsx"), key=lambda f: f.stat().st_mtime, reverse=True)
    return [{"filename": f.name, "size_kb": round(f.stat().st_size / 1024, 1)} for f in files]


@router.get("/reports/{filename}")
async def download_report(filename: str):
    """Download a generated XLSX report."""
    filepath = REPORTS_DIR / filename
    if not filepath.exists() or not filepath.name.endswith(".xlsx"):
        raise HTTPException(404, "Report not found")
    return FileResponse(
        path=filepath,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
