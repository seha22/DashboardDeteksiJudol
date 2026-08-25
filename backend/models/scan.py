from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel, Column
import sqlalchemy as sa


class ScanResult(SQLModel, table=True):
    __tablename__ = "scan_results"

    id: Optional[int] = Field(default=None, primary_key=True)
    input_type: str = Field(max_length=16)          # text | url
    raw_input: str = Field(max_length=5000)
    classification: str = Field(max_length=32)       # judol | hoaks | mixed | clean
    risk_score: int = Field(default=0)               # 0–100
    signals: str = Field(default="[]")               # JSON string
    scan_mode: str = Field(default="string_only")    # string_only | fetch_confirmed
    scanned_by: Optional[int] = Field(default=None, foreign_key="users.id")
    status: str = Field(default="baru", max_length=32)
    assignee_id: Optional[int] = Field(default=None, foreign_key="users.id")
    feedback: Optional[str] = Field(default=None, max_length=16)
    feedback_classification: Optional[str] = Field(default=None, max_length=32)
    created_at: datetime = Field(default_factory=datetime.utcnow)
