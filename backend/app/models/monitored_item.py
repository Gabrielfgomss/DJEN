import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ItemType(str, enum.Enum):
    PROCESSO = "processo"
    TERMO = "termo"
    PESSOA = "pessoa"


class MonitoredItem(Base):
    __tablename__ = "monitored_items"
    __table_args__ = (
        Index("ix_monitored_items_client_type_active", "client_id", "item_type", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    item_type: Mapped[ItemType] = mapped_column(
        Enum(ItemType, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    value: Mapped[str] = mapped_column(String(512), nullable=False)
    tribunal: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    client = relationship("Client", back_populates="monitored_items")
