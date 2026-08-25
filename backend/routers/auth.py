from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from auth.utils import verify_password, create_access_token
from auth.dependencies import get_current_user
from database import get_session
from models.user import User
from schemas.user import LoginRequest, TokenResponse, UserRead
from utils.audit import log_action

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, session: Session = Depends(get_session)) -> TokenResponse:
    user = session.exec(select(User).where(User.username == body.username)).first()
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username atau password salah.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akun tidak aktif.",
        )
    username, role = user.username, user.role
    token = create_access_token({"sub": username, "role": role})
    log_action(session, user_id=user.id, action="login", detail={"username": username})
    return TokenResponse(access_token=token, role=role, username=username)


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
