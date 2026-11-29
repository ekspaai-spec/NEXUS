from datetime import timedelta

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import ExpiredSignatureError, InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from .audit import log_action
from .config import ACCESS_TOKEN_MINUTES, LOCKOUT_MINUTES, LOCKOUT_THRESHOLD
from .database import get_db
from .errors import ApiError
from .models import User, utcnow
from .schemas import LoginRequest, TokenResponse, UserResponse
from .security import create_access_token, decode_token, verify_password

router = APIRouter()
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise ApiError(401, "unauthorized", "Kimlik doğrulama gerekli.")
    try:
        payload = decode_token(credentials.credentials)
    except ExpiredSignatureError:
        raise ApiError(401, "token_expired", "Oturum süresi dolmuş.") from None
    except InvalidTokenError:
        raise ApiError(401, "invalid_token", "Geçersiz oturum.") from None
    user = db.get(User, payload.get("sub"))
    if user is None or not user.is_active:
        raise ApiError(401, "unauthorized", "Kimlik doğrulama gerekli.")
    if user.locked_until is not None and user.locked_until > utcnow():
        raise ApiError(423, "account_locked", "Hesap kilitli; yöneticinize başvurun.")
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise ApiError(403, "forbidden", "Bu işlem için yetkiniz yok.")
        return user

    return dependency


@router.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    username = body.username.strip().lower()
    user = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if user is None:
        raise ApiError(401, "invalid_credentials", "Kullanıcı adı veya parola hatalı.")
    now = utcnow()
    if user.locked_until is not None and user.locked_until > now:
        raise ApiError(423, "account_locked", "Hesap kilitli; yöneticinize başvurun.")
    if not user.is_active:
        raise ApiError(401, "invalid_credentials", "Kullanıcı adı veya parola hatalı.")
    if not verify_password(body.password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= LOCKOUT_THRESHOLD:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
            user.failed_attempts = 0
        db.commit()
        raise ApiError(401, "invalid_credentials", "Kullanıcı adı veya parola hatalı.")
    user.failed_attempts = 0
    user.locked_until = None
    db.commit()
    log_action(db, user.id, "login", "success")
    db.commit()
    token = create_access_token(user.id, user.role)
    return TokenResponse(
        access_token=token,
        expires_in=ACCESS_TOKEN_MINUTES * 60,
        role=user.role,
    )


@router.get("/auth/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> User:
    return user
