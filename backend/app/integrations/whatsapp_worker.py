"""Run as a separate process: python -m app.integrations.whatsapp_worker."""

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


def deliver_one(client):
    with SessionLocal.begin() as db:
        db.execute(
            text("""
            UPDATE whatsapp_deliveries SET status='uncertain'
            WHERE status='sending' AND due_at < now() - interval '5 minutes'
        """)
        )
        row = (
            db.execute(
                text("""
            SELECT d.id,d.kind,d.attempts,c.phone,b.start_at,b.status,b.service_name,
                   biz.name,e.created_at,c.consent_at,u.active
            FROM whatsapp_deliveries d
            JOIN booking_notice_events e ON e.id=d.event_id
            JOIN bookings b ON b.id=e.booking_id AND b.business_id=e.business_id
            JOIN businesses biz ON biz.id=b.business_id
            JOIN users u ON u.id=d.user_id
            LEFT JOIN whatsapp_contacts c ON c.user_id=d.user_id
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
            and row["phone"]
            and row["consent_at"]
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
                "UPDATE whatsapp_deliveries SET status=:state, due_at=now(), attempts=attempts+1 WHERE id=:id"
            ),
            {"state": state, "id": row["id"]},
        )
    if state == "skipped":
        return True
    values = [
        LABELS[row["kind"]],
        row["name"],
        row["service_name"],
        row["start_at"].astimezone(ZoneInfo("Asia/Almaty")).strftime("%d.%m.%Y %H:%M"),
    ]
    payload = {
        "messaging_product": "whatsapp",
        "to": row["phone"],
        "type": "template",
        "template": {
            "name": settings.whatsapp_template,
            "language": {"code": settings.whatsapp_language},
            "components": [
                {
                    "type": "body",
                    "parameters": [{"type": "text", "text": " ".join(v.split())} for v in values],
                }
            ],
        },
    }
    provider_id = None
    state = "uncertain"
    try:
        response = client.post(
            f"https://graph.facebook.com/{settings.whatsapp_api_version}/{settings.whatsapp_phone_id}/messages",
            json=payload,
            headers={"Authorization": f"Bearer {settings.whatsapp_access_token}"},
            timeout=10,
        )
        if response.is_success:
            provider_id = response.json()["messages"][0]["id"]
            state = "accepted"
        elif response.status_code == 429:
            state = "pending" if row["attempts"] < 4 else "failed"
        elif response.status_code < 500:
            state = "failed"
    except (httpx.HTTPError, ValueError, KeyError, IndexError):
        pass  # The provider may already have accepted the message.
    with SessionLocal.begin() as db:
        db.execute(
            text("""
            UPDATE whatsapp_deliveries SET status=:state, provider_id=:provider,
                due_at=now()+(:delay * interval '1 second') WHERE id=:id
        """),
            {
                "state": state,
                "provider": provider_id,
                "delay": 60 * 2 ** row["attempts"],
                "id": row["id"],
            },
        )
    return True


def main():
    if not settings.whatsapp_enabled:
        raise SystemExit("WhatsApp configuration is incomplete")
    with httpx.Client() as client:
        while True:
            if not deliver_one(client):
                time.sleep(5)


if __name__ == "__main__":
    main()
