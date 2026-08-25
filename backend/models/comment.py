from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class CaseComment(SQLModel, table=True):
    __tablename__ = "case_comments"

    id: Optional[int] = Field(default=None, primary_key=True)
    scan_id: int = Field(foreign_key="scan_results.id")
    author_id: int = Field(foreign_key="users.id")
    body: str = Field(max_length=2000)
    created_at: datetime = Field(default_factory=datetime.utcnow)
