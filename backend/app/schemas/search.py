from datetime import date

from pydantic import BaseModel


class SearchTriggerRequest(BaseModel):
    target_date: date | None = None


class HistoricalSearchRequest(BaseModel):
    client_id: str
    date_start: date
    date_end: date


class SearchResponse(BaseModel):
    message: str
    total_matches: int = 0
    xlsx_filename: str | None = None
    email_sent: bool = False
