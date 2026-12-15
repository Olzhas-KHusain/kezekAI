from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import Membership, User

password_hash = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(user_id: UUID) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)
    return jwt.encode({"sub": str(user_id), "exp": expires}, settings.jwt_secret, algorithm="HS256")


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session_cookie: str | None = Cookie(default=None, alias="kezekai_session"),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials if credentials else session_cookie
    if token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Требуется вход")
    try:
        subject = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])["sub"]
        user_id = UUID(subject)
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Сессия недействительна"
        ) from None
    user = db.get(User, user_id)
    if user is None or not user.active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Учётная запись недоступна"
        )
    return user


def business_membership(db: Session, user: User, business_id: UUID, role: str) -> Membership:
    membership = (
        db.query(Membership)
        .filter_by(user_id=user.id, business_id=business_id, role=role)
        .one_or_none()
    )
    if membership is None:
        raise HTTPException(status_code=403, detail="Нет доступа к данным этого бизнеса")
    return membership
