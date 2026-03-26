"""Dashboard stats endpoints."""

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.client import Client
from app.models.monitored_item import MonitoredItem
from app.models.send_log import EmailStatus, SendLog

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


class DashboardStats(BaseModel):
    total_clients: int
    total_items: int
    sends_today: int
    sends_failed_today: int
    total_sends: int


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    clients_count = await db.scalar(
        select(func.count(Client.id)).where(Client.is_active.is_(True))
    )
    items_count = await db.scalar(
        select(func.count(MonitoredItem.id)).where(MonitoredItem.is_active.is_(True))
    )
    total_sends = await db.scalar(select(func.count(SendLog.id)))
    sends_today = await db.scalar(
        select(func.count(SendLog.id)).where(SendLog.executed_at >= today_start)
    )
    sends_failed_today = await db.scalar(
        select(func.count(SendLog.id)).where(
            SendLog.executed_at >= today_start,
            SendLog.email_status == EmailStatus.FAILED,
        )
    )

    return DashboardStats(
        total_clients=clients_count or 0,
        total_items=items_count or 0,
        sends_today=sends_today or 0,
        sends_failed_today=sends_failed_today or 0,
        total_sends=total_sends or 0,
    )
