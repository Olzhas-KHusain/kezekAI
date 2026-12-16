"""Run as a separate process: python -m app.integrations.email_worker."""

import time
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import text

from app.config import settings
from app.db import SessionLocal
from app.integrations.email_messages import message
from app.integrations.telegram_messages import DEFAULT_LANGUAGE, normalize_language


def deliver_one(client) -> bool:
    with SessionLocal.begin() as db:
        db.execute(
            text("""
            UPDATE email_deliveries SET status='uncertain'
            WHERE status='sending' AND due_at < now() - interval '5 minutes'
        """)
        )
        row = (
            db.execute(
                text("""
            SELECT d.id,d.kind,d.attempts,b.start_at,b.status,b.service_name,
                   biz.name,e.created_at,u.active,u.email,
                   u.telegram_language AS message_language,
                   o.new_start_at AS offer_start, o.status AS offer_status,
                   o.expires_at > now() AS offer_valid
            FROM email_deliveries d
            JOIN booking_notice_events e ON e.id=d.event_id
            JOIN bookings b ON b.id=e.booking_id AND b.business_id=e.business_id
            JOIN businesses biz ON biz.id=b.business_id
            JOIN users u ON u.id=d.user_id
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
        permitted = bool(row["active"] and row["email"])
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
                "UPDATE email_deliveries SET status=:state, due_at=now(), "
                "attempts=attempts+1 WHERE id=:id"
            ),
            {"state": state, "id": row["id"]},
        )
    if state == "skipped":
        return True
    shown_at = row["offer_start"] if row["kind"] == "early_offer" else row["start_at"]
    when = shown_at.astimezone(ZoneInfo("Asia/Almaty")).strftime("%d.%m.%Y %H:%M")
    language = normalize_language(row["message_language"]) or DEFAULT_LANGUAGE
    subject, body = message(language, row["kind"], row["name"], row["service_name"], when)
    provider_id = None
    state = "uncertain"
    retry_after = 60
    try:
        response = client.post(
            f"{settings.resend_api_base}/emails",
            headers={
                "Authorization": f"Bearer {settings.resend_api_key}",
                "User-Agent": "KezekAI-email/1.0",
            },
            json={
                "from": settings.resend_from,
                "to": [row["email"]],
                "subject": subject,
                "text": body,
            },
            timeout=10,
        )
        if response.is_success:
            try:
                provider_id = str(response.json()["id"])
                state = "accepted"
            except (ValueError, KeyError, TypeError):
                state = "uncertain"
        elif response.status_code == 429:
            try:
                retry_after = int(response.headers.get("Retry-After", 60))
            except (ValueError, TypeError):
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
            UPDATE email_deliveries SET status=:state, provider_id=:provider,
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
    if not settings.resend_enabled:
        raise SystemExit("Resend configuration is incomplete")
    with httpx.Client() as client:
        while True:
            while deliver_one(client):
                pass
            time.sleep(1)


if __name__ == "__main__":
    main()
