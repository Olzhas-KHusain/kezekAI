"""Password recovery: a one-time six-digit code delivered by the Telegram bot."""

import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from uuid import UUID, uuid4

import httpx
from sqlalchemy import text

from app.config import settings
from app.integrations.telegram_messages import DEFAULT_LANGUAGE, normalize_language
from app.integrations.telegram_messages import text as localized_text

_issued_codes: dict[UUID, str] = {}


def hash_code(code: str, user_id: UUID) -> str:
    return hashlib.sha256(f"{user_id}:{code}".encode()).hexdigest()


def request_code(db, user) -> tuple[str, int | None, str] | None:
    """Create a reset code. Returns (code, chat_id, language) or None."""
    testing = settings.app_env == "test"
    row = (
        db.execute(
            text(
                """
                SELECT c.chat_id, u.telegram_language AS language
                FROM telegram_contacts c
                JOIN users u ON u.id = c.user_id
                WHERE c.user_id = :uid
                """
            ),
            {"uid": user.id},
        )
        .mappings()
        .first()
    )
    chat_id = row["chat_id"] if row else None
    language = normalize_language(row["language"] if row else None) or DEFAULT_LANGUAGE
    if chat_id is None and not testing:
        return None
    recent = db.scalar(
        text(
            """
            SELECT count(*) FROM password_resets
            WHERE user_id=:uid AND created_at > now() - make_interval(mins => :window)
            """
        ),
        {"uid": user.id, "window": settings.password_reset_window_minutes},
    )
    if recent >= settings.password_reset_requests_per_window:
        return None
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.execute(
        text("UPDATE password_resets SET used_at=now() WHERE user_id=:uid AND used_at IS NULL"),
        {"uid": user.id},
    )
    db.execute(
        text(
            """
            INSERT INTO password_resets (id, user_id, code_hash, expires_at)
            VALUES (:id, :uid, :hash, now() + make_interval(mins => :ttl))
            """
        ),
        {
            "id": uuid4(),
            "uid": user.id,
            "hash": hash_code(code, user.id),
            "ttl": settings.password_reset_ttl_minutes,
        },
    )
    db.commit()
    if testing:
        _issued_codes[user.id] = code
    return code, chat_id, language


def issued_code(user) -> str | None:
    """Return the last code issued in test mode. Never available in production."""
    if settings.app_env != "test":
        return None
    return _issued_codes.get(user.id)


def deliver(chat_id: int, code: str, language: str = DEFAULT_LANGUAGE) -> bool:
    """Send the code to the linked Telegram chat. Never raises."""
    if not settings.telegram_enabled:
        return False
    try:
        response = httpx.post(
            f"{settings.telegram_api_base}/bot{settings.telegram_bot_token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": localized_text(
                    language,
                    "password_reset",
                    code=code,
                    minutes=settings.password_reset_ttl_minutes,
                ),
                "disable_web_page_preview": True,
            },
            timeout=10,
        )
    except httpx.HTTPError:
        return False
    return response.is_success


def consume(db, user, code: str) -> bool:
    """Check a code once. Wrong guesses count against the attempt limit."""
    row = (
        db.execute(
            text(
                """
                SELECT id, code_hash, attempts, expires_at <= now() AS expired
                FROM password_resets
                WHERE user_id=:uid AND used_at IS NULL
                ORDER BY created_at DESC
                LIMIT 1
                FOR UPDATE
                """
            ),
            {"uid": user.id},
        )
        .mappings()
        .first()
    )
    if row is None:
        return False
    if row["expired"] or row["attempts"] >= settings.password_reset_max_attempts:
        return False
    if hmac.compare_digest(row["code_hash"], hash_code(code, user.id)):
        db.execute(
            text("UPDATE password_resets SET used_at=:now WHERE id=:id"),
            {"now": datetime.now(timezone.utc), "id": row["id"]},
        )
        db.commit()
        _issued_codes.pop(user.id, None)
        return True
    attempts = row["attempts"] + 1
    db.execute(
        text("UPDATE password_resets SET attempts=:attempts WHERE id=:id"),
        {"attempts": attempts, "id": row["id"]},
    )
    db.commit()
    if attempts >= settings.password_reset_max_attempts:
        _issued_codes.pop(user.id, None)
    return False
