from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.api.deps import make_session_response, user_view
from app.config import settings
from app.db import get_db
from app.models import User
from app.onboarding import register_owner
from app.schemas import LoginInput, OwnerInput, RegisterInput, SessionView, UserView
from app.security import current_user, hash_password, verify_password

router = APIRouter()


@router.post("/auth/register", response_model=SessionView, status_code=201)
def register(payload: RegisterInput, response: Response, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(status_code=409, detail="Аккаунт с такой почтой уже существует")
    user = User(
        email=email,
        name=payload.name.strip(),
        password_hash=hash_password(payload.password),
        role="customer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return make_session_response(user, db, response)


@router.post("/auth/token", response_model=SessionView)
def login(payload: LoginInput, response: Response, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    user = db.query(User).filter_by(email=email, active=True).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Почта или пароль неверны")
    return make_session_response(user, db, response)


@router.post("/auth/logout")
def logout(response: Response, user: User = Depends(current_user)):
    response.delete_cookie(
        key="kezekai_session",
        path="/",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return {"status": "signed_out"}


@router.get("/auth/me", response_model=UserView)
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_view(db, user)


@router.post("/auth/register-owner", response_model=SessionView, status_code=201)
def signup_business(payload: OwnerInput, response: Response, db: Session = Depends(get_db)):
    return make_session_response(register_owner(db, payload), db, response)
