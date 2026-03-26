import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.models.send_log import EmailStatus, JobType


class SendLogResponse(BaseModel):
    id: uuid.UUID
    client_id: uuid.UUID
    job_type: JobType
    date_range_start: date
    date_range_end: date
    total_rows: int
    items_matched: int
    email_sent_to: str
    email_status: EmailStatus
    error_message: str | None
    xlsx_filename: str
    executed_at: datetime

    model_config = {"from_attributes": True}
