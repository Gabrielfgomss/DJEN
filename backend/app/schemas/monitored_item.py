import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.monitored_item import ItemType


class MonitoredItemCreate(BaseModel):
    item_type: ItemType
    value: str
    tribunal: str | None = None


class MonitoredItemBulkCreate(BaseModel):
    item_type: ItemType = ItemType.PROCESSO
    values: list[str]
    tribunal: str | None = None


class MonitoredItemUpdate(BaseModel):
    value: str | None = None
    tribunal: str | None = None
    is_active: bool | None = None


class MonitoredItemResponse(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    item_type: ItemType
    value: str
    tribunal: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
