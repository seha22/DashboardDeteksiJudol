from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_validator

VALID_CATEGORIES = {"judol", "hoaks"}


class KeywordCreate(BaseModel):
    keyword: str
    weight: int
    category: str
    sub_category: str = ""

    @field_validator("keyword")
    @classmethod
    def not_empty(cls, v: str) -> str:
        v = v.strip().lower()
        if not v:
            raise ValueError("keyword tidak boleh kosong.")
        if len(v) > 128:
            raise ValueError("keyword maksimal 128 karakter.")
        return v

    @field_validator("weight")
    @classmethod
    def valid_weight(cls, v: int) -> int:
        if not (1 <= v <= 100):
            raise ValueError("weight harus antara 1 dan 100.")
        return v

    @field_validator("category")
    @classmethod
    def valid_category(cls, v: str) -> str:
        if v not in VALID_CATEGORIES:
            raise ValueError(f"category harus salah satu dari: {VALID_CATEGORIES}")
        return v


class KeywordUpdate(BaseModel):
    keyword: Optional[str] = None
    weight: Optional[int] = None
    category: Optional[str] = None
    sub_category: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("keyword")
    @classmethod
    def not_empty(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip().lower()
            if not v:
                raise ValueError("keyword tidak boleh kosong.")
            if len(v) > 128:
                raise ValueError("keyword maksimal 128 karakter.")
        return v

    @field_validator("weight")
    @classmethod
    def valid_weight(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and not (1 <= v <= 100):
            raise ValueError("weight harus antara 1 dan 100.")
        return v

    @field_validator("category")
    @classmethod
    def valid_category(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_CATEGORIES:
            raise ValueError(f"category harus salah satu dari: {VALID_CATEGORIES}")
        return v


class KeywordRead(BaseModel):
    id: int
    keyword: str
    weight: int
    category: str
    sub_category: str
    is_active: bool
    created_by: Optional[int]
    created_at: datetime
    updated_at: Optional[datetime]
    source: str = "db"  # always "db" for custom keywords; hardcoded ones show "builtin"
