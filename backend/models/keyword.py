from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel


class CustomKeyword(SQLModel, table=True):
    __tablename__ = "custom_keywords"

    id: Optional[int] = Field(default=None, primary_key=True)
    keyword: str = Field(max_length=128)
    weight: int = Field(default=15)          # 1–100
    category: str = Field(max_length=16)     # judol | hoaks
    sub_category: str = Field(default="", max_length=64)
    is_active: bool = Field(default=True)
    created_by: Optional[int] = Field(default=None, foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)
