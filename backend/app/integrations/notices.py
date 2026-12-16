from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import text

from app.config import settings
from app.models import Membership


def record_change(db, booking, actor, kind):
    event_id = uuid4()
    db.execute(
        text("""
        INSERT INTO booking_notice_events (id, business_id, booking_id, actor_id, kind)
        VALUES (:id, :business, :booking, :actor, :kind)
    """),
        {
            "id": event_id,
            "business": booking.business_id,
            "booking": booking.id,
            "actor": actor.id,
            "kind": kind,
        },
    )

    if (
        not settings.whatsapp_enabled
        and not settings.telegram_enabled
        and not settings.resend_enabled
    ):
        return
    now = datetime.now(timezone.utc)
    recipients = set()
    if kind in ("requested", "cancelled"):
        admins = db.query(Membership.user_id).filter_by(
            business_id=booking.business_id, role="admin"
        )
        recipients.update(uid for (uid,) in admins if uid != actor.id)
    if (
        kind in ("confirmed", "reassigned", "cancelled", "completed", "moved")
        and actor.id != booking.customer_user_id
    ):
        recipients.add(booking.customer_user_id)
    if kind == "moved":
        admins = db.query(Membership.user_id).filter_by(
            business_id=booking.business_id, role="admin"
        )
        recipients.update(uid for (uid,) in admins if uid != actor.id)
    if kind == "early_offer":
        recipients.add(booking.customer_user_id)

    def enqueue(uid, category, due):
        db.execute(
            text("""
            INSERT INTO whatsapp_deliveries (id,event_id,user_id,kind,due_at)
            SELECT :id,:event,user_id,:kind,:due FROM whatsapp_contacts
            WHERE user_id=:uid AND consent_at IS NOT NULL AND phone IS NOT NULL
        """),
            dict(id=uuid4(), event=event_id, uid=uid, kind=category, due=due),
        )

    def enqueue_telegram(uid, category, due):
        db.execute(
            text("""
            INSERT INTO telegram_deliveries (id,event_id,user_id,kind,due_at)
            SELECT :id,:event,user_id,:kind,:due FROM telegram_contacts
            WHERE user_id=:uid AND consent_at IS NOT NULL AND chat_id IS NOT NULL
        """),
            dict(id=uuid4(), event=event_id, uid=uid, kind=category, due=due),
        )

    def enqueue_email(uid, category, due):
        db.execute(
            text("""
            INSERT INTO email_deliveries (id,event_id,user_id,kind,due_at)
            SELECT :id,:event,id,:kind,:due FROM users
            WHERE id=:uid AND active=true AND email IS NOT NULL AND email <> ''
        """),
            dict(id=uuid4(), event=event_id, uid=uid, kind=category, due=due),
        )

    channels = []
    if settings.whatsapp_enabled:
        channels.append((enqueue, settings.whatsapp_reminder_minutes))
    if settings.telegram_enabled:
        channels.append((enqueue_telegram, settings.telegram_reminder_minutes))
    if settings.resend_enabled:
        channels.append((enqueue_email, settings.email_reminder_minutes))
    for put, reminder_minutes in channels:
        for uid in recipients:
            put(uid, kind, now)
        if kind == "confirmed":
            due = booking.start_at - timedelta(minutes=reminder_minutes)
            if due > now:
                put(booking.customer_user_id, "reminder", due)
