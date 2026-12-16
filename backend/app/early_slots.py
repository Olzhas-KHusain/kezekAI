"""Offer a waiting customer an earlier free slot for the same service and employee."""

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.booking import BUSINESS_TIMEZONE, available_starts
from app.config import settings
from app.integrations.notices import record_change
from app.models import Booking, Business, Job, User

ACTIVE = ("requested", "confirmed")


def owned_booking(db: Session, user: User, booking_id: UUID) -> Booking:
    booking = (
        db.query(Booking)
        .filter_by(id=booking_id, customer_user_id=user.id)
        .with_for_update()
        .first()
    )
    if not booking:
        raise HTTPException(404, "Запись не найдена")
    return booking


def move_allowed(db: Session, booking: Booking) -> bool:
    if booking.status not in ACTIVE:
        return False
    if booking.start_at <= datetime.now(timezone.utc):
        return False
    if booking.status == "confirmed":
        job = db.query(Job).filter_by(booking_id=booking.id).one_or_none()
        if not job or job.status != "assigned":
            return False
    return True


def enable(db: Session, user: User, booking_id: UUID):
    booking = owned_booking(db, user, booking_id)
    if not move_allowed(db, booking):
        raise HTTPException(409, "Для этой записи перенос уже недоступен")
    db.execute(
        text("""
            INSERT INTO early_slot_watches
                (booking_id, business_id, customer_user_id, active, created_at, updated_at)
            VALUES (:bid, :biz, :uid, true, now(), now())
            ON CONFLICT (booking_id) DO UPDATE SET active=true, updated_at=now()
        """),
        {"bid": booking.id, "biz": booking.business_id, "uid": user.id},
    )
    db.commit()
    return {"enabled": True}


def disable(db: Session, user: User, booking_id: UUID):
    owned_booking(db, user, booking_id)
    db.execute(
        text(
            "UPDATE early_slot_watches SET active=false, updated_at=now() "
            "WHERE booking_id=:bid AND customer_user_id=:uid"
        ),
        {"bid": booking_id, "uid": user.id},
    )
    db.execute(
        text(
            "UPDATE early_slot_offers SET status='withdrawn', responded_at=now() "
            "WHERE booking_id=:bid AND status='offered'"
        ),
        {"bid": booking_id},
    )
    db.commit()
    return {"enabled": False}


def state(db: Session, user: User):
    watching = db.execute(
        text("""
            SELECT w.booking_id
            FROM early_slot_watches w
            JOIN bookings b ON b.id=w.booking_id
            WHERE w.customer_user_id=:uid AND w.active
              AND b.status IN ('requested', 'confirmed') AND b.start_at > now()
            ORDER BY b.start_at
        """),
        {"uid": user.id},
    ).all()
    offers = (
        db.execute(
            text("""
                SELECT o.id, o.booking_id, b.service_name,
                       o.new_start_at, o.new_end_at, o.expires_at
                FROM early_slot_offers o
                JOIN bookings b ON b.id=o.booking_id
                WHERE b.customer_user_id=:uid
                  AND o.status='offered' AND o.expires_at > now()
                  AND b.status IN ('requested', 'confirmed') AND b.start_at > now()
                ORDER BY o.new_start_at
            """),
            {"uid": user.id},
        )
        .mappings()
        .all()
    )
    return {
        "watching": [row[0] for row in watching],
        "offers": [dict(row) for row in offers],
    }


def offer_earlier_slots(db: Session, actor: User, cancelled: Booking) -> int:
    """Create offers for waiting bookings when `cancelled` frees its interval."""
    db.execute(
        text(
            "UPDATE early_slot_offers SET status='expired', responded_at=now() "
            "WHERE status='offered' AND expires_at <= now()"
        )
    )
    db.execute(
        text(
            "UPDATE early_slot_watches SET active=false, updated_at=now() "
            "WHERE booking_id=:bid"
        ),
        {"bid": cancelled.id},
    )
    db.execute(
        text(
            "UPDATE early_slot_offers SET status='withdrawn', responded_at=now() "
            "WHERE booking_id=:bid AND status='offered'"
        ),
        {"bid": cancelled.id},
    )
    business = db.get(Business, cancelled.business_id)
    if business is None:
        return 0
    rows = db.execute(
        text("""
            SELECT w.booking_id
            FROM early_slot_watches w
            JOIN bookings b ON b.id=w.booking_id
            WHERE w.business_id=:biz AND w.active
              AND b.id <> :cancelled
              AND b.status IN ('requested', 'confirmed')
              AND b.employee_user_id=:employee
              AND b.service_id=:service
              AND b.start_at > :freed_start AND b.start_at > now()
            ORDER BY b.start_at
            LIMIT 50
        """),
        {
            "biz": cancelled.business_id,
            "cancelled": cancelled.id,
            "employee": cancelled.employee_user_id,
            "service": cancelled.service_id,
            "freed_start": cancelled.start_at,
        },
    ).all()
    day = cancelled.start_at.astimezone(BUSINESS_TIMEZONE).date()
    created = 0
    for (booking_id,) in rows:
        booking = db.get(Booking, booking_id)
        active_offer = db.scalar(
            text(
                "SELECT count(*) FROM early_slot_offers "
                "WHERE booking_id=:bid AND status='offered' AND expires_at > now()"
            ),
            {"bid": booking_id},
        )
        if active_offer:
            continue
        starts = available_starts(
            db, business, booking, booking.employee_user_id, day, exclude_id=booking.id
        )
        earlier = [
            start
            for start in starts
            if cancelled.start_at <= start < booking.start_at
        ]
        if not earlier:
            continue
        new_start = min(earlier)
        new_end = new_start + timedelta(minutes=booking.duration_minutes)
        db.execute(
            text("""
                INSERT INTO early_slot_offers
                    (id, watch_booking_id, business_id, booking_id, new_start_at,
                     new_end_at, status, expires_at, created_at)
                VALUES (:id, :bid, :biz, :bid, :start, :end, 'offered',
                        now() + make_interval(mins => :ttl), now())
            """),
            {
                "id": uuid4(),
                "bid": booking.id,
                "biz": booking.business_id,
                "start": new_start,
                "end": new_end,
                "ttl": settings.early_slot_offer_minutes,
            },
        )
        record_change(db, booking, actor, "early_offer")
        created += 1
    return created


def _update_reminders(db: Session, booking: Booking):
    for table, minutes in (
        ("telegram_deliveries", settings.telegram_reminder_minutes),
        ("whatsapp_deliveries", settings.whatsapp_reminder_minutes),
        ("email_deliveries", settings.email_reminder_minutes),
    ):
        due = booking.start_at - timedelta(minutes=minutes)
        db.execute(
            text(f"""
                UPDATE {table} d
                SET status = CASE WHEN :due <= now() THEN 'skipped' ELSE d.status END,
                    due_at = GREATEST(:due, now())
                WHERE d.kind='reminder' AND d.status='pending'
                  AND d.event_id IN (
                      SELECT id FROM booking_notice_events WHERE booking_id=:bid
                  )
            """),
            {"due": due, "bid": booking.id},
        )


def accept(db: Session, user: User, offer_id: UUID) -> Booking:
    offer = (
        db.execute(
            text("""
                SELECT o.id, o.booking_id, o.new_start_at, o.new_end_at, o.status,
                       o.expires_at <= now() AS expired, b.customer_user_id
                FROM early_slot_offers o
                JOIN bookings b ON b.id=o.booking_id
                WHERE o.id=:id
            """),
            {"id": offer_id},
        )
        .mappings()
        .first()
    )
    if not offer or offer["customer_user_id"] != user.id:
        raise HTTPException(404, "Предложение не найдено")
    if offer["status"] == "accepted":
        return db.get(Booking, offer["booking_id"])
    if offer["status"] != "offered" or offer["expired"]:
        raise HTTPException(409, "Предложение уже недействительно")
    booking_id = offer["booking_id"]
    business_id = db.scalar(
        text("SELECT business_id FROM bookings WHERE id=:bid"), {"bid": booking_id}
    )
    business = db.query(Business).filter_by(id=business_id).with_for_update().one()
    offer = (
        db.execute(
            text("""
                SELECT booking_id, new_start_at, new_end_at, status,
                       expires_at <= now() AS expired
                FROM early_slot_offers WHERE id=:id FOR UPDATE
            """),
            {"id": offer_id},
        )
        .mappings()
        .one()
    )
    if offer["status"] != "offered" or offer["expired"]:
        raise HTTPException(409, "Предложение уже недействительно")
    booking = (
        db.query(Booking)
        .filter_by(id=offer["booking_id"])
        .with_for_update()
        .one()
    )
    if not move_allowed(db, booking):
        raise HTTPException(409, "Для этой записи перенос уже недоступен")
    day = offer["new_start_at"].astimezone(BUSINESS_TIMEZONE).date()
    starts = available_starts(
        db, business, booking, booking.employee_user_id, day, exclude_id=booking.id
    )
    if offer["new_start_at"] not in starts:
        db.execute(
            text(
                "UPDATE early_slot_offers SET status='withdrawn', responded_at=now() "
                "WHERE id=:id AND status='offered'"
            ),
            {"id": offer_id},
        )
        db.commit()
        raise HTTPException(409, "Это время уже занято")
    try:
        with db.begin_nested():
            booking.start_at = offer["new_start_at"]
            booking.end_at = offer["new_end_at"]
            db.flush()
    except IntegrityError as exc:
        if exc.orig.diag.constraint_name != "ex_booking_employee_time_overlap":
            raise
        db.execute(
            text(
                "UPDATE early_slot_offers SET status='withdrawn', responded_at=now() "
                "WHERE id=:id AND status='offered'"
            ),
            {"id": offer_id},
        )
        db.commit()
        raise HTTPException(409, "Это время уже занято") from None
    db.execute(
        text(
            "UPDATE early_slot_offers SET status='accepted', responded_at=now() "
            "WHERE id=:id"
        ),
        {"id": offer_id},
    )
    db.execute(
        text(
            "UPDATE early_slot_watches SET active=false, updated_at=now() "
            "WHERE booking_id=:bid"
        ),
        {"bid": booking.id},
    )
    db.execute(
        text(
            "UPDATE early_slot_offers SET status='withdrawn', responded_at=now() "
            "WHERE booking_id=:bid AND status='offered' AND id<>:id"
        ),
        {"bid": booking.id, "id": offer_id},
    )
    _update_reminders(db, booking)
    record_change(db, booking, user, "moved")
    db.commit()
    return booking


def decline(db: Session, user: User, offer_id: UUID):
    offer = (
        db.execute(
            text("""
                SELECT o.status, b.customer_user_id
                FROM early_slot_offers o
                JOIN bookings b ON b.id=o.booking_id
                WHERE o.id=:id
            """),
            {"id": offer_id},
        )
        .mappings()
        .first()
    )
    if not offer or offer["customer_user_id"] != user.id:
        raise HTTPException(404, "Предложение не найдено")
    if offer["status"] == "accepted":
        raise HTTPException(409, "Предложение уже принято")
    if offer["status"] == "offered":
        db.execute(
            text(
                "UPDATE early_slot_offers SET status='declined', responded_at=now() "
                "WHERE id=:id AND status='offered'"
            ),
            {"id": offer_id},
        )
        db.commit()
    return {"status": "declined"}
