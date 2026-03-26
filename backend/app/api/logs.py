"""Send log endpoints."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.send_log import SendLog
from app.schemas.send_log import SendLogResponse

router = APIRouter(tags=["logs"])


@router.get("/api/clients/{client_id}/logs", response_model=list[SendLogResponse])
async def list_client_logs(
    client_id: uuid.UUID,
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SendLog)
        .where(SendLog.client_id == client_id)
        .order_by(SendLog.executed_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/api/logs", response_model=list[SendLogResponse])
async def list_all_logs(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SendLog)
        .order_by(SendLog.executed_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()
