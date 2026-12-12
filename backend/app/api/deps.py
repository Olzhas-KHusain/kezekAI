from fastapi import HTTPException, Response
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Business, Membership, User
from app.schemas import SessionView, UserView
from app.security import create_access_token


def user_view(db: Session, user: User) -> UserView:
    membership = db.query(Membership).filter_by(user_id=user.id).first()
    return UserView(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        business_id=membership.business_id if membership else None,
    )


def require_role(user: User, role: str):
    if user.role != role:
        raise HTTPException(status_code=403, detail="Недостаточно прав")


def get_admin_business(db: Session, user: User) -> Business:
    require_role(user, "admin")
    membership = db.query(Membership).filter_by(user_id=user.id, role="admin").first()
    if membership is None:
        raise HTTPException(status_code=403, detail="Не найден бизнес администратора")
    business = (
        db.query(Business)
        .filter_by(id=membership.business_id, active=True)
        .with_for_update()
        .one_or_none()
    )
    if business is None:
        raise HTTPException(status_code=404, detail="Бизнес не найден")
    return business


def make_session_response(user: User, db: Session, response: Response) -> SessionView:
    token = create_access_token(user.id)
    response.set_cookie(
        key="kezekai_session",
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.access_token_minutes * 60,
        path="/",
    )
    return SessionView(user=user_view(db, user))
