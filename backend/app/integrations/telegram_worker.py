"""Run as a separate process: python -m app.integrations.telegram_worker."""

import hashlib
import time
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import text

from app.config import settings
from app.db import SessionLocal
from app.integrations.telegram_messages import (
    DEFAULT_LANGUAGE,
    LANGUAGE_NAMES,
    language_from_code,
    normalize_language,
    notification_body,
    text as message_text,
)


def apply_update(db, update) -> str | None:
    if not isinstance(update, dict):
        return None
    message = update.get("message")
    if not isinstance(message, dict):
        return None
    chat = message.get("chat")
    if not isinstance(chat, dict) or chat.get("type") != "private":
        return None
    chat_id = chat.get("id")
    if not isinstance(chat_id, int):
        return None
    body = (message.get("text") or "").strip()
    if not body:
        return None
    sender = message.get("from")
    sender_language = language_from_code(sender.get("language_code") if isinstance(sender, dict) else None)
    linked_uid = db.scalar(
        text("SELECT user_id FROM telegram_contacts WHERE chat_id=:chat"),
        {"chat": chat_id},
    )
    if linked_uid is not None:
        stored = db.scalar(
            text("SELECT telegram_language FROM users WHERE id=:uid"), {"uid": linked_uid}
        )
        chat_language = normalize_language(stored) or DEFAULT_LANGUAGE
    else:
        chat_language = sender_language
    parts = body.split(maxsplit=1)
    command = parts[0].split("@")[0].lower()
    if command == "/start":
        if len(parts) < 2 or not parts[1].strip():
            return message_text(chat_language, "start_hint")
        digest = hashlib.sha256(parts[1].strip().encode()).hexdigest()
        row = (
            db.execute(
                text(
                    "SELECT user_id FROM telegram_contacts WHERE link_hash=:digest AND expires_at>now()"
                ),
                {"digest": digest},
            )
            .first()
        )
        if not row:
            return message_text(sender_language, "start_invalid")
        uid = row[0]
        user_row = (
            db.execute(
                text("SELECT active, telegram_language FROM users WHERE id=:uid"), {"uid": uid}
            )
            .first()
        )
        if not user_row or not user_row[0]:
            return message_text(sender_language, "account_inactive")
        user_language = normalize_language(user_row[1]) or DEFAULT_LANGUAGE
        busy = db.scalar(
            text(
                "SELECT user_id FROM telegram_contacts WHERE chat_id=:chat AND user_id<>:uid"
            ),
            {"chat": chat_id, "uid": uid},
        )
        if busy:
            return message_text(sender_language, "chat_busy")
        db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:chat, 0))"), {"chat": str(chat_id)})
        result = db.execute(
            text("""
            UPDATE telegram_contacts AS c
            SET chat_id=:chat, consent_at=now(), link_hash=NULL, expires_at=NULL
            WHERE c.user_id=:uid AND c.link_hash=:digest AND c.expires_at>now()
              AND NOT EXISTS (
                  SELECT 1 FROM telegram_contacts WHERE chat_id=:chat AND user_id<>:uid
              )
        """),
            {"chat": chat_id, "uid": uid, "digest": digest},
        )
        if result.rowcount == 0:
            return message_text(sender_language, "chat_busy")
        return message_text(user_language, "start_done")
    if command in ("/language", "/lang"):
        if len(parts) < 2 or not parts[1].strip():
            if linked_uid is None:
                return message_text(sender_language, "language_unlinked")
            return message_text(
                chat_language, "language_current", name=LANGUAGE_NAMES[chat_language]
            )
        requested = normalize_language(parts[1])
        if requested is None:
            return message_text(chat_language, "language_invalid")
        if linked_uid is None:
            return message_text(requested, "language_unlinked")
        db.execute(
            text("UPDATE users SET telegram_language=:lang WHERE id=:uid"),
            {"lang": requested, "uid": linked_uid},
        )
        return message_text(requested, "language_changed", name=LANGUAGE_NAMES[requested])
    if command == "/stop":
        if linked_uid is not None:
            db.execute(
                text(
                    "UPDATE telegram_deliveries SET status='skipped' WHERE user_id=:uid AND status='pending'"
                ),
                {"uid": linked_uid},
            )
            db.execute(
                text(
                    "UPDATE chat_notifications SET status='skipped' WHERE user_id=:uid AND status='pending'"
                ),
                {"uid": linked_uid},
            )
            db.execute(
                text("DELETE FROM telegram_contacts WHERE chat_id=:chat"), {"chat": chat_id}
            )
        return message_text(chat_language, "stop_done")
    return None


def send_text(client, chat_id: int, text_value: str):
    try:
        return client.post(
            f"{settings.telegram_api_base}/bot{settings.telegram_bot_token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text_value,
                "disable_web_page_preview": True,
            },
            timeout=10,
        )
    except httpx.HTTPError:
        return None


def poll_once(client) -> int:
    with SessionLocal.begin() as db:
        offset = db.scalar(
            text("SELECT update_offset FROM telegram_bot_state WHERE id=1")
        ) or 0
    try:
        response = client.get(
            f"{settings.telegram_api_base}/bot{settings.telegram_bot_token}/getUpdates",
            params={
                "offset": offset,
                "timeout": 5,
                "allowed_updates": '["message"]',
            },
            timeout=15,
        )
        if response.status_code == 409:
            # Another process polls the same bot token (issue #89). Stay quiet
            # for the queue, but make the misconfiguration visible in logs.
            print(
                "telegram: another worker is polling this bot token (409 Conflict)",
                flush=True,
            )
            return 0
        if not response.is_success:
            return 0
        updates = response.json().get("result", [])
    except (httpx.HTTPError, ValueError, AttributeError):
        return 0
    if not isinstance(updates, list):
        return 0
    handled = 0
    for update in updates:
        if not isinstance(update, dict):
            continue
        with SessionLocal.begin() as db:
            reply = apply_update(db, update)
            update_id = update.get("update_id")
            if isinstance(update_id, int):
                db.execute(
                    text("""
                    INSERT INTO telegram_bot_state (id, update_offset) VALUES (1, :off)
                    ON CONFLICT (id) DO UPDATE SET
                        update_offset=GREATEST(telegram_bot_state.update_offset, excluded.update_offset)
                """),
                    {"off": update_id + 1},
                )
        message = update.get("message")
        if reply and isinstance(message, dict):
            chat = message.get("chat")
            if isinstance(chat, dict) and isinstance(chat.get("id"), int):
                send_text(client, chat["id"], reply)
        handled += 1
    return handled


def deliver_one(client):
    with SessionLocal.begin() as db:
        db.execute(
            text("""
            UPDATE telegram_deliveries SET status='uncertain'
            WHERE status='sending' AND due_at < now() - interval '5 minutes'
        """)
        )
        row = (
            db.execute(
                text("""
            SELECT d.id,d.kind,d.attempts,c.chat_id,b.start_at,b.status,b.service_name,
                   biz.name,e.created_at,c.consent_at,u.active,u.telegram_language,
                   o.new_start_at AS offer_start, o.status AS offer_status,
                   o.expires_at > now() AS offer_valid
            FROM telegram_deliveries d
            JOIN booking_notice_events e ON e.id=d.event_id
            JOIN bookings b ON b.id=e.booking_id AND b.business_id=e.business_id
            JOIN businesses biz ON biz.id=b.business_id
            JOIN users u ON u.id=d.user_id
            LEFT JOIN telegram_contacts c ON c.user_id=d.user_id
            LEFT JOIN LATERAL (
                SELECT o.new_start_at, o.status, o.expires_at
                FROM early_slot_offers o
                WHERE o.booking_id=b.id
                ORDER BY o.created_at DESC, o.id DESC
                LIMIT 1
            ) o ON true
            WHERE d.status='pending' AND d.due_at<=now()
            ORDER BY d.due_at,d.id LIMIT 1 FOR UPDATE OF d SKIP LOCKED
        """)
            )
            .mappings()
            .first()
        )
        if not row:
            return False
        permitted = (
            row["active"]
            and row["chat_id"] is not None
            and row["consent_at"] is not None
            and row["consent_at"] <= row["created_at"]
        )
        current = dict(
            requested="requested",
            confirmed="confirmed",
            reassigned="confirmed",
            reminder="confirmed",
            completed="completed",
            cancelled="cancelled",
        )
        if row["kind"] == "early_offer":
            valid = (
                permitted
                and row["status"] in ("requested", "confirmed")
                and row["offer_status"] == "offered"
                and bool(row["offer_valid"])
            )
        elif row["kind"] == "moved":
            valid = permitted and row["status"] in ("requested", "confirmed")
        else:
            timely = row["kind"] not in ("reminder", "confirmed", "reassigned") or db.scalar(
                text("SELECT :start > now()"), {"start": row["start_at"]}
            )
            valid = permitted and timely and current[row["kind"]] == row["status"]
        state = "sending" if valid else "skipped"
        db.execute(
            text(
                "UPDATE telegram_deliveries SET status=:state, due_at=now(), attempts=attempts+1 WHERE id=:id"
            ),
            {"state": state, "id": row["id"]},
        )
    if state == "skipped":
        return True
    shown_at = row["offer_start"] if row["kind"] == "early_offer" else row["start_at"]
    when = shown_at.astimezone(ZoneInfo("Asia/Almaty")).strftime("%d.%m.%Y %H:%M")
    language = normalize_language(row["telegram_language"]) or DEFAULT_LANGUAGE
    body = notification_body(language, row["kind"], row["name"], row["service_name"], when)
    provider_id = None
    state = "uncertain"
    retry_after = 60
    try:
        response = client.post(
            f"{settings.telegram_api_base}/bot{settings.telegram_bot_token}/sendMessage",
            json={
                "chat_id": row["chat_id"],
                "text": " ".join(body.split()),
                "disable_web_page_preview": True,
            },
            timeout=10,
        )
        if response.is_success:
            try:
                provider_id = str(response.json()["result"]["message_id"])
                state = "accepted"
            except (ValueError, KeyError, TypeError):
                state = "uncertain"
        elif response.status_code == 429:
            try:
                retry_after = int(
                    response.json().get("parameters", {}).get("retry_after", 60)
                )
            except (ValueError, TypeError, AttributeError):
                retry_after = 60
            retry_after = max(1, min(retry_after, 3600))
            state = "pending" if row["attempts"] < 4 else "failed"
        elif response.status_code < 500:
            state = "failed"
    except (httpx.HTTPError, ValueError):
        pass  # The provider may already have accepted the message.
    with SessionLocal.begin() as db:
        db.execute(
            text("""
            UPDATE telegram_deliveries SET status=:state, provider_id=:provider,
                due_at=now()+(:delay * interval '1 second') WHERE id=:id
        """),
            {
                "state": state,
                "provider": provider_id,
                "delay": retry_after if state == "pending" else 0,
                "id": row["id"],
            },
        )
    return True


def deliver_chat_one(client):
    with SessionLocal.begin() as db:
        db.execute(
            text(
                """
            UPDATE chat_notifications SET status='uncertain'
            WHERE status='sending' AND due_at < now() - interval '5 minutes'
        """
            )
        )
        row = (
            db.execute(
                text(
                    """
            SELECT n.id,n.attempts,n.user_id,u.active,u.telegram_language,
                   sender.name AS sender_name,c.chat_id AS current_chat,
                   c.consent_at IS NOT NULL AND c.chat_id IS NOT NULL AS linked
            FROM chat_notifications n
            JOIN chat_messages m ON m.id=n.message_id
            JOIN users sender ON sender.id=m.sender_id
            JOIN users u ON u.id=n.user_id
            LEFT JOIN telegram_contacts c ON c.user_id=n.user_id
            WHERE n.status='pending' AND n.due_at<=now()
            ORDER BY n.due_at,n.id LIMIT 1 FOR UPDATE OF n SKIP LOCKED
        """
                )
            )
            .mappings()
            .first()
        )
        if not row:
            return False
        valid = bool(row["active"] and row["linked"] and row["current_chat"] is not None)
        state = "sending" if valid else "skipped"
        db.execute(
            text(
                "UPDATE chat_notifications SET status=:state, due_at=now(), "
                "attempts=attempts+1 WHERE id=:id"
            ),
            {"state": state, "id": row["id"]},
        )
    if state == "skipped":
        return True
    language = normalize_language(row["telegram_language"]) or DEFAULT_LANGUAGE
    body = message_text(language, "chat_message", name=row["sender_name"])
    provider_id = None
    state = "uncertain"
    retry_after = 60
    try:
        response = client.post(
            f"{settings.telegram_api_base}/bot{settings.telegram_bot_token}/sendMessage",
            json={
                "chat_id": row["current_chat"],
                "text": " ".join(body.split()),
                "disable_web_page_preview": True,
            },
            timeout=10,
        )
        if response.is_success:
            try:
                provider_id = str(response.json()["result"]["message_id"])
                state = "accepted"
            except (ValueError, KeyError, TypeError):
                state = "uncertain"
        elif response.status_code == 429:
            try:
                retry_after = int(
                    response.json().get("parameters", {}).get("retry_after", 60)
                )
            except (ValueError, TypeError, AttributeError):
                retry_after = 60
            retry_after = max(1, min(retry_after, 3600))
            state = "pending" if row["attempts"] < 4 else "failed"
        elif response.status_code < 500:
            state = "failed"
    except (httpx.HTTPError, ValueError):
        pass  # The provider may already have accepted the message.
    with SessionLocal.begin() as db:
        db.execute(
            text(
                """
            UPDATE chat_notifications SET status=:state, provider_id=:provider,
                due_at=now()+(:delay * interval '1 second') WHERE id=:id
        """
            ),
            {
                "state": state,
                "provider": provider_id,
                "delay": retry_after if state == "pending" else 0,
                "id": row["id"],
            },
        )
    return True


def main():
    if not settings.telegram_enabled:
        raise SystemExit("Telegram configuration is incomplete")
    with httpx.Client() as client:
        while True:
            poll_once(client)
            while deliver_one(client):
                pass
            while deliver_chat_one(client):
                pass
            time.sleep(1)


if __name__ == "__main__":
    main()
