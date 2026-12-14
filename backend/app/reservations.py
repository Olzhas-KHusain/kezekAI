from datetime import datetime, timedelta
from hashlib import sha256

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.booking import BUSINESS_TIMEZONE, available_starts
from app.catalog import find_business, quote
from app.integrations.notices import record_change
from app.models import Booking, BookingAddon, PaymentStatus, Receipt, Service
from app.payments import amount_for, expire_overdue, hold_expiry, require_provider
from app.team import qualified


def replay(db, actor, key, action, data, resource=None):
    digest = sha256((action + ":" + str(resource) + ":" + data).encode()).hexdigest()
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:identity,0))"),
        {"identity": str(actor.id) + key},
    )
    prev = db.get(Receipt, (actor.id, key))
    if prev and prev.fingerprint != digest:
        raise HTTPException(409, "Ключ запроса уже использован")
    return prev, Receipt(
        actor_user_id=actor.id,
        request_key=key,
        operation=action,
        fingerprint=digest,
        resource_id=resource,
    )


def candidates(db, business, service_id, interval, start_at, exclude=None):
    day = start_at.astimezone(BUSINESS_TIMEZONE).date()
    for emp in qualified(db, business.id, service_id):
        if start_at in available_starts(db, business, interval, emp.id, day, exclude):
            yield emp


def reserve(db, actor, data, key):
    expire_overdue(db)
    business = find_business(db, data.business_slug, lock=True)
    prev, receipt = replay(db, actor, key, "create", data.model_dump_json())
    if prev:
        return (
            db.query(Booking)
            .filter_by(id=prev.resource_id, customer_user_id=actor.id, business_id=business.id)
            .one()
        )
    travel = business.mode == "at_customer"
    if travel != bool(data.customer_address):
        raise HTTPException(422, "Проверьте адрес выполнения услуги")
    if data.starts_at.tzinfo is None or data.starts_at <= datetime.now(BUSINESS_TIMEZONE):
        raise HTTPException(422, "Укажите будущее время с часовым поясом")
    q = quote(db, business, data.service_id, data.addon_ids, checkout=True)
    if q.quote_version != data.quote_version:
        raise HTTPException(409, "Условия изменились. Проверьте сумму и время ещё раз")
    required = 0
    payment_expires_at = None
    if actor.role != "admin":
        service = (
            db.query(Service)
            .filter_by(id=data.service_id, business_id=business.id, active=True)
            .one()
        )
        required = amount_for(service, q.total_price_kzt)
        if required:
            require_provider(business)
            payment_expires_at = hold_expiry()
    for emp in candidates(db, business, data.service_id, q, data.starts_at):
        try:
            with db.begin_nested():
                booking = Booking(
                    business_id=business.id,
                    customer_user_id=actor.id,
                    service_id=data.service_id,
                    employee_user_id=emp.id,
                    start_at=data.starts_at,
                    end_at=data.starts_at + timedelta(minutes=q.duration_minutes),
                    idempotency_key=key,
                    mode=business.mode,
                    service_address=data.customer_address if travel else business.address,
                    payment_required_kzt=required,
                    payment_status=(
                        PaymentStatus.PENDING.value if required else PaymentStatus.NONE.value
                    ),
                    payment_expires_at=payment_expires_at,
                    **{k: v for k, v in vars(q).items() if k not in ("addons", "quote_version")},
                )
                db.add(booking)
                db.flush()
                booking.addons = [
                    BookingAddon(business_id=business.id, **addon) for addon in q.addons
                ]
                record_change(db, booking, actor, "requested")
                receipt.resource_id = booking.id
                db.add(receipt)
                db.flush()
            db.commit()
            return booking
        except IntegrityError as exc:
            if exc.orig.diag.constraint_name != "ex_booking_employee_time_overlap":
                raise
    raise HTTPException(409, "Это время уже недоступно. Выберите другое")
