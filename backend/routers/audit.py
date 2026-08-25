from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select

from auth.dependencies import require_role
from database import get_session
from models.audit import AuditLog
from models.user import User
from schemas.audit import AuditLogRead

router = APIRouter()

AUDIT_READERS = require_role(["admin", "auditor"])


@router.get("/", response_model=list[AuditLogRead])
def list_audit_logs(
    session: Session = Depends(get_session),
    _: User = Depends(AUDIT_READERS),
    user_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
    target_id: Optional[int] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
) -> list[AuditLogRead]:
    stmt = select(AuditLog)
    if user_id is not None:
        stmt = stmt.where(AuditLog.user_id == user_id)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if target_id is not None:
        stmt = stmt.where(AuditLog.target_id == target_id)
    if date_from:
        stmt = stmt.where(AuditLog.created_at >= date_from)
    if date_to:
        stmt = stmt.where(AuditLog.created_at <= date_to)
    stmt = stmt.order_by(AuditLog.created_at.desc())
    offset = (page - 1) * page_size
    records = session.exec(stmt.offset(offset).limit(page_size)).all()
    return [
        AuditLogRead(
            id=r.id,
            user_id=r.user_id,
            action=r.action,
            target_id=r.target_id,
            detail=r.detail,
            created_at=r.created_at,
        )
        for r in records
    ]
