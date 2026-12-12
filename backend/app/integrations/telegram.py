from uuid import UUID

import httpx

from app.booking import BUSINESS_TIMEZONE
from app.config import settings
from app.db import SessionLocal
from app.models import Booking, Business, NotificationOutbox, Service


def send_telegram_notification(booking_id: UUID):
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return
    db = SessionLocal()
    try:
        outbox = (
            db.query(NotificationOutbox)
            .filter_by(booking_id=booking_id, provider="telegram")
            .first()
        )
        booking = db.get(Booking, booking_id)
        if outbox is None or booking is None:
            return
        service = db.get(Service, booking.service_id)
        business = db.get(Business, booking.business_id)
        message = (
            f"Новая запись: {service.name if service else 'Услуга'}\n"
            f"{booking.start_at.astimezone(BUSINESS_TIMEZONE).strftime('%d.%m.%Y %H:%M')} · {business.name if business else 'KezekAI'}"
        )
        response = httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
            json={"chat_id": settings.telegram_chat_id, "text": message},
            timeout=5.0,
        )
        response.raise_for_status()
        outbox.state = "sent"
    except Exception:
        if "outbox" in locals() and outbox is not None:
            outbox.state = "failed"
            outbox.attempts += 1
    finally:
        db.commit()
        db.close()
