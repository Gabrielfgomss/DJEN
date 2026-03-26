"""Client CRUD endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.client import Client
from app.models.monitored_item import MonitoredItem, ItemType
from app.models.send_log import SendLog
from app.schemas.client import ClientCreate, ClientResponse, ClientUpdate, ClientWithStats

router = APIRouter(prefix="/api/clients", tags=["clients"])


@router.get("", response_model=list[ClientResponse])
async def list_clients(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Client).where(Client.is_active.is_(True)).offset(skip).limit(limit)
    )
    return result.scalars().all()


@router.post("", response_model=ClientResponse, status_code=201)
async def create_client(data: ClientCreate, db: AsyncSession = Depends(get_db)):
    client = Client(name=data.name, email=data.email)
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return client


@router.get("/{client_id}", response_model=ClientWithStats)
async def get_client(client_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")

    # Compute stats
    items_result = await db.execute(
        select(
            MonitoredItem.item_type,
            func.count(MonitoredItem.id),
        )
        .where(MonitoredItem.client_id == client_id, MonitoredItem.is_active.is_(True))
        .group_by(MonitoredItem.item_type)
    )
    type_counts = {row[0]: row[1] for row in items_result.all()}

    sends_result = await db.execute(
        select(func.count(SendLog.id), func.max(SendLog.executed_at))
        .where(SendLog.client_id == client_id)
    )
    sends_row = sends_result.one()

    return ClientWithStats(
        id=client.id,
        name=client.name,
        email=client.email,
        is_active=client.is_active,
        created_at=client.created_at,
        updated_at=client.updated_at,
        total_items=sum(type_counts.values()),
        total_processos=type_counts.get(ItemType.PROCESSO, 0),
        total_termos=type_counts.get(ItemType.TERMO, 0),
        total_pessoas=type_counts.get(ItemType.PESSOA, 0),
        total_sends=sends_row[0],
        last_send_at=sends_row[1],
    )


@router.put("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: uuid.UUID,
    data: ClientUpdate,
    db: AsyncSession = Depends(get_db),
):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(client, field, value)
    await db.commit()
    await db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=204)
async def delete_client(client_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    client.is_active = False
    await db.commit()
