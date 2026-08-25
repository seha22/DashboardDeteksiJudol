from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, field_validator


# ── Auth schemas ─────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str

    @field_validator("username", "password")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Field tidak boleh kosong.")
        return v.strip()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


# ── User schemas ──────────────────────────────────────────────────────────────
class UserRead(BaseModel):
    id: int
    username: str
    role: str
    is_active: bool
    created_at: datetime


class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "operator"

    @field_validator("role")
    @classmethod
    def valid_role(cls, v: str) -> str:
        allowed = {"admin", "operator", "auditor"}
        if v not in allowed:
            raise ValueError(f"Role harus salah satu dari: {allowed}")
        return v

    @field_validator("username")
    @classmethod
    def username_clean(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3 or len(v) > 64:
            raise ValueError("Username harus 3–64 karakter.")
        return v


class UserUpdate(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[str] = None

    @field_validator("role")
    @classmethod
    def valid_role(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in {"admin", "operator", "auditor"}:
            raise ValueError("Role tidak valid.")
        return v
