import hashlib
import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User
from app.security import current_user

router = APIRouter()


@router.get("/notifications/telegram")
def preferences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    active = db.scalar(
        text("SELECT chat_id IS NOT NULL FROM telegram_contacts WHERE user_id=:uid"),
        {"uid": user.id},
    )
    return {"available": settings.telegram_enabled, "subscribed": bool(active)}


@router.post("/notifications/telegram/link")
def link(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not settings.telegram_enabled:
        raise HTTPException(503, "Telegram ещё не подключён")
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


@router.post("/notifications/telegram/unsubscribe")
def unsubscribe(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(
        text(
            "UPDATE telegram_deliveries SET status='skipped' WHERE user_id=:uid AND status='pending'"
        ),
        {"uid": user.id},
    )
    db.execute(text("DELETE FROM telegram_contacts WHERE user_id=:uid"), {"uid": user.id})
    db.commit()
    return {"subscribed": False}
