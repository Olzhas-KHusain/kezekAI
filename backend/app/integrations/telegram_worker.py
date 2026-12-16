"""Run as a separate process: python -m app.integrations.telegram_worker."""

import hashlib
import time
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import text

from app.config import settings
from app.db import SessionLocal

LABELS = {
    "requested": "Новая заявка",
    "confirmed": "Запись подтверждена",
    "cancelled": "Запись отменена",
    "reassigned": "Изменён исполнитель",
    "completed": "Услуга выполнена",
    "reminder": "Напоминание о записи",
}

START_HINT = (
    "Чтобы подключить уведомления, откройте ссылку из личного кабинета KezekAI."
)
START_DONE = "Telegram подключён. Уведомления о записях включены. Отключить: /stop."
START_INVALID = "Ссылка недействительна или истекла. Откройте новую ссылку в личном кабинете KezekAI."
CHAT_BUSY = "Этот чат Telegram уже подключён к другому аккаунту."
ACCOUNT_INACTIVE = "Аккаунт недоступен."
STOP_DONE = "Уведомления отключены."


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
    parts = body.split(maxsplit=1)
    command = parts[0].split("@")[0].lower()
    if command == "/start":
        if len(parts) < 2 or not parts[1].strip():
            return START_HINT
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
            return START_INVALID
        uid = row[0]
        active = db.scalar(text("SELECT active FROM users WHERE id=:uid"), {"uid": uid})
        if not active:
            return ACCOUNT_INACTIVE
        busy = db.scalar(
            text(
                "SELECT user_id FROM telegram_contacts WHERE chat_id=:chat AND user_id<>:uid"
            ),
            {"chat": chat_id, "uid": uid},
        )
        if busy:
            return CHAT_BUSY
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
            return CHAT_BUSY
        return START_DONE
    if command == "/stop":
        uid = db.scalar(
            text("SELECT user_id FROM telegram_contacts WHERE chat_id=:chat"),
            {"chat": chat_id},
        )
        if uid is None:
            return STOP_DONE
        db.execute(
            text(
                "UPDATE telegram_deliveries SET status='skipped' WHERE user_id=:uid AND status='pending'"
            ),
            {"uid": uid},
        )
        db.execute(
            text("DELETE FROM telegram_contacts WHERE chat_id=:chat"), {"chat": chat_id}
        )
        return STOP_DONE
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
                   biz.name,e.created_at,c.consent_at,u.active
            FROM telegram_deliveries d
            JOIN booking_notice_events e ON e.id=d.event_id
            JOIN bookings b ON b.id=e.booking_id AND b.business_id=e.business_id
            JOIN businesses biz ON biz.id=b.business_id
            JOIN users u ON u.id=d.user_id
            LEFT JOIN telegram_contacts c ON c.user_id=d.user_id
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
        timely = row["kind"] not in ("reminder", "confirmed", "reassigned") or db.scalar(
            text("SELECT :start > now()"), {"start": row["start_at"]}
        )
        state = (
            "sending"
            if permitted and timely and current[row["kind"]] == row["status"]
            else "skipped"
        )
        db.execute(
            text(
                "UPDATE telegram_deliveries SET status=:state, due_at=now(), attempts=attempts+1 WHERE id=:id"
            ),
            {"state": state, "id": row["id"]},
        )
    if state == "skipped":
        return True
    when = row["start_at"].astimezone(ZoneInfo("Asia/Almaty")).strftime("%d.%m.%Y %H:%M")
    body = (
        f"{LABELS[row['kind']]}. {row['name']} — {row['service_name']}. "
        f"Дата и время по Алматы — {when}. "
        "Управлять записью можно в личном кабинете KezekAI. Для отключения отправьте /stop."
    )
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


def main():
    if not settings.telegram_enabled:
        raise SystemExit("Telegram configuration is incomplete")
    with httpx.Client() as client:
        while True:
            poll_once(client)
            while deliver_one(client):
                pass
            time.sleep(1)


if __name__ == "__main__":
    main()
