import hashlib
import secrets
from typing import Literal

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User
from app.security import current_user

router = APIRouter()

Language = Literal["ru", "kk", "en"]


class LanguageInput(BaseModel):
    language: Language


class LinkInput(BaseModel):
    language: Language


@router.get("/notifications/telegram")
def preferences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    active = db.scalar(
        text("SELECT chat_id IS NOT NULL FROM telegram_contacts WHERE user_id=:uid"),
        {"uid": user.id},
    )
    language = db.scalar(
        text("SELECT telegram_language FROM users WHERE id=:uid"), {"uid": user.id}
    )
    return {
        "available": settings.telegram_enabled,
        "subscribed": bool(active),
        "language": language or "ru",
    }


@router.post("/notifications/telegram/link")
def link(
    payload: LinkInput = Body(default=None),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not settings.telegram_enabled:
        raise HTTPException(503, "Telegram ещё не подключён")
    if payload is not None:
        db.execute(
            text("UPDATE users SET telegram_language=:lang WHERE id=:uid"),
            {"lang": payload.language, "uid": user.id},
        )
    code = secrets.token_urlsafe(24)
    digest = hashlib.sha256(code.encode()).hexdigest()
    db.execute(
        text("""
        INSERT INTO telegram_contacts (user_id,link_hash,expires_at)
        VALUES (:uid,:digest,now()+interval '10 minutes')
        ON CONFLICT (user_id) DO UPDATE SET link_hash=excluded.link_hash,
            expires_at=excluded.expires_at
    """),
        {"uid": user.id, "digest": digest},
    )
    db.commit()
    return {"url": "https://t.me/" + settings.telegram_bot_username + "?start=" + code}


@router.post("/notifications/telegram/language")
def set_language(
    payload: LanguageInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    db.execute(
        text("UPDATE users SET telegram_language=:lang WHERE id=:uid"),
        {"lang": payload.language, "uid": user.id},
    )
    db.commit()
    return {"language": payload.language}


@router.post("/notifications/telegram/unsubscribe")
def unsubscribe(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(
        text(
            "UPDATE telegram_deliveries SET status='skipped' WHERE user_id=:uid AND status='pending'"
        ),
        {"uid": user.id},
    )
    db.execute(
        text(
            "UPDATE chat_notifications SET status='skipped' WHERE user_id=:uid AND status='pending'"
        ),
        {"uid": user.id},
    )
    db.execute(text("DELETE FROM telegram_contacts WHERE user_id=:uid"), {"uid": user.id})
    db.commit()
    return {"subscribed": False}
