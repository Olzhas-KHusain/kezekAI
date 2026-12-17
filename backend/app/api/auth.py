from fastapi import Request, APIRouter, BackgroundTasks, Depends, HTTPException, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import password_reset
from app.analytics import attribute, synthetic
from app.api.deps import make_session_response, user_view
from app.config import settings
from app.db import get_db
from app.models import User
from app.onboarding import register_owner
from app.schemas import (
    LoginInput,
    OwnerInput,
    PasswordChangeInput,
    PasswordChanged,
    PasswordResetConfirmInput,
    PasswordResetInput,
    PasswordResetSent,
    PasswordResetTestCode,
    RegisterInput,
    SessionView,
    UserView,
)
from app.security import current_user, hash_password, verify_password

router = APIRouter()

WRONG_CODE = "Код неверен или истёк"


def find_user(db: Session, email: str) -> User | None:
    return (
        db.query(User)
        .filter(func.lower(User.email) == email.strip().lower(), User.active.is_(True))
        .first()
    )


@router.post("/auth/register", response_model=SessionView, status_code=201)
def register(
    request: Request, tasks: BackgroundTasks, payload: RegisterInput, response: Response,
    db: Session = Depends(get_db),
):
    email = str(payload.email).strip().lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(status_code=409, detail="Аккаунт с такой почтой уже существует")
    user = User(
        email=email,
        name=payload.name.strip(),
        password_hash=hash_password(payload.password),
        role="customer",
        analytics_origin="TEST/SYNTHETIC" if synthetic(request) else "UNKNOWN",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    attribute(tasks, request, user.id)
    return make_session_response(user, db, response)


@router.post("/auth/token", response_model=SessionView)
def login(payload: LoginInput, response: Response, db: Session = Depends(get_db)):
    user = find_user(db, str(payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Почта или пароль неверны")
    return make_session_response(user, db, response)


@router.post("/auth/logout")
def logout(response: Response, user: User = Depends(current_user)):
    response.delete_cookie("product_visitor", path="/")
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


@router.post("/auth/password/change", response_model=PasswordChanged)
def change_password(
    payload: PasswordChangeInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=401, detail="Текущий пароль неверен")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=422, detail="Новый пароль совпадает с текущим")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return PasswordChanged()


@router.post("/auth/password/reset", response_model=PasswordResetSent, status_code=202)
def request_password_reset(
    payload: PasswordResetInput,
    tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    user = find_user(db, str(payload.email))
    result = password_reset.request_code(db, user) if user else None
    if result:
        code, chat_id, language = result
        if chat_id is not None:
            tasks.add_task(password_reset.deliver, chat_id, code, language)
    return PasswordResetSent()


@router.post("/auth/password/reset/confirm", response_model=PasswordChanged)
def confirm_password_reset(payload: PasswordResetConfirmInput, db: Session = Depends(get_db)):
    user = find_user(db, str(payload.email))
    if user is None or not password_reset.consume(db, user, payload.code):
        raise HTTPException(status_code=401, detail=WRONG_CODE)
    user.password_hash = hash_password(payload.password)
    db.commit()
    return PasswordChanged()


@router.post("/auth/password/reset/test-code", response_model=PasswordResetTestCode)
def password_reset_test_code(payload: PasswordResetInput, db: Session = Depends(get_db)):
    if settings.app_env != "test":
        raise HTTPException(status_code=404, detail="Не найдено")
    user = find_user(db, str(payload.email))
    code = password_reset.issued_code(user) if user else None
    if not code:
        raise HTTPException(status_code=404, detail="Код ещё не запрашивался")
    return PasswordResetTestCode(code=code)


@router.post("/auth/register-owner", response_model=SessionView, status_code=201)
def signup_business(
    request: Request, tasks: BackgroundTasks, payload: OwnerInput, response: Response,
    db: Session = Depends(get_db),
):
    user = register_owner(db, payload, synthetic=synthetic(request))
    attribute(tasks, request, user.id)
    return make_session_response(user, db, response)
