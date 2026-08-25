from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from auth.dependencies import get_current_user, require_role
from database import get_session
from models.keyword import CustomKeyword
from models.user import User
from schemas.keyword import KeywordCreate, KeywordRead, KeywordUpdate
from utils.audit import log_action

router = APIRouter()

ADMIN_ONLY = require_role(["admin"])


def _to_read(kw: CustomKeyword) -> KeywordRead:
    return KeywordRead(
        id=kw.id,
        keyword=kw.keyword,
        weight=kw.weight,
        category=kw.category,
        sub_category=kw.sub_category,
        is_active=kw.is_active,
        created_by=kw.created_by,
        created_at=kw.created_at,
        updated_at=kw.updated_at,
        source="db",
    )


@router.get("/", response_model=List[KeywordRead])
def list_keywords(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
    include_inactive: bool = False,
) -> List[KeywordRead]:
    stmt = select(CustomKeyword)
    if not include_inactive:
        stmt = stmt.where(CustomKeyword.is_active == True)  # noqa: E712
    stmt = stmt.order_by(CustomKeyword.category, CustomKeyword.keyword)
    records = session.exec(stmt).all()
    return [_to_read(r) for r in records]


@router.post("/", response_model=KeywordRead, status_code=status.HTTP_201_CREATED)
def create_keyword(
    body: KeywordCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(ADMIN_ONLY),
) -> KeywordRead:
    # Prevent duplicate active keywords
    existing = session.exec(
        select(CustomKeyword).where(
            CustomKeyword.keyword == body.keyword,
            CustomKeyword.is_active == True,  # noqa: E712
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Keyword '{body.keyword}' sudah ada dan aktif.",
        )

    kw = CustomKeyword(
        keyword=body.keyword,
        weight=body.weight,
        category=body.category,
        sub_category=body.sub_category,
        created_by=current_user.id,
    )
    session.add(kw)
    session.commit()
    session.refresh(kw)
    log_action(
        session,
        user_id=current_user.id,
        action="keyword_create",
        target_id=kw.id,
        detail={"keyword": kw.keyword, "category": kw.category, "weight": kw.weight},
    )
    return _to_read(kw)


@router.put("/{keyword_id}", response_model=KeywordRead)
def update_keyword(
    keyword_id: int,
    body: KeywordUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(ADMIN_ONLY),
) -> KeywordRead:
    kw = session.get(CustomKeyword, keyword_id)
    if kw is None:
        raise HTTPException(status_code=404, detail="Keyword tidak ditemukan.")

    if body.keyword is not None:
        kw.keyword = body.keyword
    if body.weight is not None:
        kw.weight = body.weight
    if body.category is not None:
        kw.category = body.category
    if body.sub_category is not None:
        kw.sub_category = body.sub_category
    if body.is_active is not None:
        kw.is_active = body.is_active
    kw.updated_at = datetime.utcnow()

    session.add(kw)
    session.commit()
    session.refresh(kw)
    log_action(
        session,
        user_id=current_user.id,
        action="keyword_update",
        target_id=kw.id,
        detail={"keyword": kw.keyword, "is_active": kw.is_active},
    )
    return _to_read(kw)


@router.delete("/{keyword_id}", response_model=KeywordRead)
def delete_keyword(
    keyword_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(ADMIN_ONLY),
) -> KeywordRead:
    """Soft-delete: sets is_active=False. Records are never destroyed."""
    kw = session.get(CustomKeyword, keyword_id)
    if kw is None:
        raise HTTPException(status_code=404, detail="Keyword tidak ditemukan.")
    kw.is_active = False
    kw.updated_at = datetime.utcnow()
    session.add(kw)
    session.commit()
    session.refresh(kw)
    log_action(
        session,
        user_id=current_user.id,
        action="keyword_delete",
        target_id=kw.id,
        detail={"keyword": kw.keyword},
    )
    return _to_read(kw)
