import hashlib
import hmac
import json
import re
import secrets
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User
from app.security import current_user

router = APIRouter()
webhook = APIRouter()


@router.get("/notifications/whatsapp")
def preferences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    active = db.scalar(
        text("SELECT phone IS NOT NULL FROM whatsapp_contacts WHERE user_id=:uid"), {"uid": user.id}
    )
    return {"available": settings.whatsapp_enabled, "subscribed": bool(active)}


@router.post("/notifications/whatsapp/link")
def link(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not settings.whatsapp_enabled:
        raise HTTPException(503, "WhatsApp ещё не подключён")
    code = secrets.token_urlsafe(24)
    digest = hashlib.sha256(code.encode()).hexdigest()
    db.execute(
        text("""
        INSERT INTO whatsapp_contacts (user_id,challenge_hash,expires_at)
        VALUES (:uid,:digest,now()+interval '10 minutes')
        ON CONFLICT (user_id) DO UPDATE SET challenge_hash=excluded.challenge_hash,
            expires_at=excluded.expires_at
    """),
        {"uid": user.id, "digest": digest},
    )
    db.commit()
    return {
        "url": "https://wa.me/" + settings.whatsapp_phone_number + "?text=" + quote("KEZEK " + code)
    }


@router.post("/notifications/whatsapp/unsubscribe")
def unsubscribe(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.execute(
        text(
            "UPDATE whatsapp_deliveries SET status='skipped' WHERE user_id=:uid AND status='pending'"
        ),
        {"uid": user.id},
    )
    db.execute(text("DELETE FROM whatsapp_contacts WHERE user_id=:uid"), {"uid": user.id})
    db.commit()
    return {"subscribed": False}


@webhook.get("/api/whatsapp/webhook", response_class=PlainTextResponse)
def verify(request: Request):
    params = request.query_params
    if (
        not settings.whatsapp_enabled
        or params.get("hub.mode") != "subscribe"
        or not hmac.compare_digest(
            params.get("hub.verify_token", "").encode(), settings.whatsapp_verify_token.encode()
        )
    ):
        raise HTTPException(403)
    return params.get("hub.challenge", "")


def apply_message(db, message):
    phone = message.get("from", "")
    if not re.fullmatch(r"[1-9][0-9]{6,14}", phone):
        return
    body = (message.get("text") or {}).get("body", "").strip()
    if body.casefold() in ("стоп", "stop"):
        db.execute(
            text("""
            UPDATE whatsapp_deliveries SET status='skipped'
            WHERE status='pending' AND user_id IN (SELECT user_id FROM whatsapp_contacts WHERE phone=:phone)
        """),
            {"phone": phone},
        )
        db.execute(text("DELETE FROM whatsapp_contacts WHERE phone=:phone"), {"phone": phone})
        return
    match = re.fullmatch(r"KEZEK ([A-Za-z0-9_-]{32})", body)
    if not match:
        return
    digest = hashlib.sha256(match[1].encode()).hexdigest()
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:phone, 0))"), {"phone": phone})
    db.execute(
        text("""
        UPDATE whatsapp_contacts AS c SET phone=:phone, consent_at=now(),challenge_hash=NULL,expires_at=NULL
        WHERE challenge_hash=:digest AND expires_at>now()
          AND NOT EXISTS (SELECT 1 FROM whatsapp_contacts WHERE phone=:phone AND user_id<>c.user_id)
    """),
        {"phone": phone, "digest": digest},
    )


@webhook.post("/api/whatsapp/webhook")
async def receive(request: Request, db: Session = Depends(get_db)):
    if not settings.whatsapp_enabled:
        raise HTTPException(503)
    raw = await request.body()
    signature = (
        "sha256=" + hmac.new(settings.whatsapp_app_secret.encode(), raw, hashlib.sha256).hexdigest()
    )
    if not hmac.compare_digest(
        signature.encode(), request.headers.get("x-hub-signature-256", "").encode()
    ):
        raise HTTPException(403)
    try:
        envelope = json.loads(raw)
    except (ValueError, UnicodeError):
        raise HTTPException(400, "Некорректный JSON") from None
    if not isinstance(envelope, dict) or not isinstance(envelope.get("entry", []), list):
        raise HTTPException(400, "Некорректное событие")
    for entry in envelope.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            if value.get("metadata", {}).get("phone_number_id") != settings.whatsapp_phone_id:
                continue
            for status in value.get("statuses", []):
                delivery_state = status.get("status")
                if delivery_state in ("sent", "delivered", "read", "failed"):
                    db.execute(
                        text("""
                        UPDATE whatsapp_deliveries SET status=:state
                        WHERE provider_id=:provider AND (
                            (status IN ('accepted','sent','uncertain') AND :state IN ('delivered','read','failed'))
                            OR (status='accepted' AND :state='sent')
                            OR (status='delivered' AND :state='read')
                        )
                    """),
                        {"state": delivery_state, "provider": status.get("id")},
                    )
            for message in value.get("messages", []):
                apply_message(db, message)
    db.commit()
    return {"ok": True}
