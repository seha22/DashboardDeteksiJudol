from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from auth.dependencies import get_current_user, require_role
from auth.utils import hash_password
from database import get_session
from models.user import User
from schemas.user import UserCreate, UserRead, UserUpdate
from utils.audit import log_action

router = APIRouter()

ADMIN_ONLY = require_role(["admin"])


@router.get("/", response_model=List[UserRead])
def list_users(
    session: Session = Depends(get_session),
    _: User = Depends(ADMIN_ONLY),
) -> List[User]:
    return list(session.exec(select(User)).all())


@router.post("/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    body: UserCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(ADMIN_ONLY),
) -> User:
    existing = session.exec(select(User).where(User.username == body.username)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username sudah digunakan.")
    user = User(
        username=body.username,
        hashed_password=hash_password(body.password),
        role=body.role,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    log_action(session, user_id=current_user.id, action="create_user", target_id=user.id,
               detail={"username": user.username, "role": user.role})
    return user


@router.put("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    body: UserUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(ADMIN_ONLY),
) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User tidak ditemukan.")
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.role is not None:
        old_role = user.role
        user.role = body.role
        log_action(session, user_id=current_user.id, action="role_change", target_id=user.id,
                   detail={"from": old_role, "to": body.role})
    session.add(user)
    session.commit()
    session.refresh(user)
    return user
