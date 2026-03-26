import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr


class ClientCreate(BaseModel):
    name: str
    email: str


class ClientUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    is_active: bool | None = None


class ClientResponse(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ClientWithStats(ClientResponse):
    total_items: int = 0
    total_processos: int = 0
    total_termos: int = 0
    total_pessoas: int = 0
    total_sends: int = 0
    last_send_at: datetime | None = None
