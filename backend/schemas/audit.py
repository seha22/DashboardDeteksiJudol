from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class AuditLogRead(BaseModel):
    id: int
    user_id: Optional[int]
    action: str
    target_id: Optional[int]
    detail: str          # raw JSON string — frontend parses it
    created_at: datetime


class AuditFilter(BaseModel):
    user_id: Optional[int] = None
    action: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    page: int = 1
    page_size: int = 50
