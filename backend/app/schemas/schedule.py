import uuid
from datetime import datetime

from pydantic import BaseModel


class ScheduleCreate(BaseModel):
    cron_expression: str
    is_active: bool = True


class ScheduleUpdate(BaseModel):
    cron_expression: str | None = None
    is_active: bool | None = None


class ScheduleResponse(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    cron_expression: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
