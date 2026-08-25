from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    action: str = Field(max_length=64)   # login | scan | export | delete | role_change
    target_id: Optional[int] = Field(default=None)
    detail: str = Field(default="{}")    # JSON string
    created_at: datetime = Field(default_factory=datetime.utcnow)
