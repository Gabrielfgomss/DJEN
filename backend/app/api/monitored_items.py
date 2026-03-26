"""Monitored items CRUD endpoints."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.models.monitored_item import ItemType, MonitoredItem
from app.schemas.monitored_item import (
    MonitoredItemBulkCreate,
    MonitoredItemCreate,
    MonitoredItemResponse,
    MonitoredItemUpdate,
)

router = APIRouter(tags=["monitored_items"])


@router.get("/api/clients/{client_id}/items", response_model=list[MonitoredItemResponse])
async def list_items(
    client_id: uuid.UUID,
    item_type: ItemType | None = None,
    is_active: bool = True,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    query = select(MonitoredItem).where(
        MonitoredItem.client_id == client_id,
        MonitoredItem.is_active.is_(is_active),
    )
    if item_type:
        query = query.where(MonitoredItem.item_type == item_type)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/api/clients/{client_id}/items", response_model=MonitoredItemResponse, status_code=201)
async def create_item(
    client_id: uuid.UUID,
    data: MonitoredItemCreate,
    db: AsyncSession = Depends(get_db),
):
    item = MonitoredItem(
        client_id=client_id,
        item_type=data.item_type,
        value=data.value,
        tribunal=data.tribunal,
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/api/clients/{client_id}/items/bulk", status_code=201)
async def bulk_create_items(
    client_id: uuid.UUID,
    data: MonitoredItemBulkCreate,
    db: AsyncSession = Depends(get_db),
):
    """Import items in bulk. Expects a list of values (e.g., process numbers)."""
    items = []
    for value in data.values:
        value = value.strip()
        if not value:
            continue
        item = MonitoredItem(
            client_id=client_id,
            item_type=data.item_type,
            value=value,
            tribunal=data.tribunal,
        )
        db.add(item)
        items.append(item)

    await db.commit()
    return {"created": len(items)}


@router.put("/api/items/{item_id}", response_model=MonitoredItemResponse)
async def update_item(
    item_id: uuid.UUID,
    data: MonitoredItemUpdate,
    db: AsyncSession = Depends(get_db),
):
    item = await db.get(MonitoredItem, item_id)
    if not item:
        raise HTTPException(404, "Item not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    await db.commit()
    await db.refresh(item)
    return item


@router.delete("/api/items/{item_id}", status_code=204)
async def delete_item(item_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    item = await db.get(MonitoredItem, item_id)
    if not item:
        raise HTTPException(404, "Item not found")
    item.is_active = False
    await db.commit()
