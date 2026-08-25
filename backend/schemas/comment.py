from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_validator


class CommentCreate(BaseModel):
    body: str

    @field_validator("body")
    @classmethod
    def body_not_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("body must not be empty")
        return stripped


class CommentRead(BaseModel):
    id: int
    scan_id: int
    author_id: int
    author_username: Optional[str]
    body: str
    created_at: datetime
