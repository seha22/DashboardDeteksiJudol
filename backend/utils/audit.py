"""
Audit logging utility.

log_action() is called from routers to record significant actions.
The audit_logs table is append-only — there is no delete function here.
"""

import json
from typing import Any, Optional

from sqlmodel import Session

from models.audit import AuditLog


def log_action(
    session: Session,
    *,
    user_id: Optional[int],
    action: str,
    target_id: Optional[int] = None,
    detail: Optional[dict[str, Any]] = None,
) -> None:
    """Append an audit log entry. Commits immediately (fire-and-forget)."""
    entry = AuditLog(
        user_id=user_id,
        action=action,
        target_id=target_id,
        detail=json.dumps(detail or {}, ensure_ascii=False),
    )
    session.add(entry)
    session.commit()
