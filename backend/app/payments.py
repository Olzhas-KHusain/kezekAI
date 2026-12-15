"""Payment lifecycle: amount snapshot, hold expiry, provider callback, simulator."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.integrations import freedompay
from app.models import (
    Booking,
    BookingStatus,
    Business,
    Payment,
    PaymentMode,
    PaymentStatus,
    Service,
    StatusEvent,
)
from app.payment_crypto import decrypt_secret, encrypt_secret

OPEN_STATUSES = ("created", "pending")
CALLBACK_SCRIPT = freedompay.RESULT_SCRIPT


def now() -> datetime:
    return datetime.now(timezone.utc)


def amount_for(service: Service, total_price_kzt: int) -> int:
    if service.payment_mode == PaymentMode.FULL.value:
        return total_price_kzt
    if service.payment_mode == PaymentMode.DEPOSIT.value:
        return service.deposit_kzt or 0
    return 0


def configured(business: Business) -> bool:
    return bool(business.payment_merchant_id and business.payment_secret_enc)


def provider_available(business: Business) -> bool:
    return settings.payments_fake_enabled or (settings.payments_ready and configured(business))


def require_provider(business: Business) -> None:
    if not provider_available(business):
        raise HTTPException(
            409,
            "Онлайн-оплата для этого заведения ещё не настроена. "
            "Выберите другую услугу или свяжитесь с заведением.",
        )


def expire_overdue(db: Session, business_id: UUID | None = None) -> int:
    """Cancel unpaid holds whose 15-minute window has passed.

    There is no always-on scheduler: every entry point that reads or changes
    bookings calls this first, so a stale hold can never block a real booking.
    """
    moment = now()
    query = db.query(Booking).filter(
        Booking.payment_status == PaymentStatus.PENDING.value,
        Booking.status == BookingStatus.REQUESTED.value,
        Booking.payment_expires_at.is_not(None),
        Booking.payment_expires_at <= moment,
    )
    if business_id:
        query = query.filter(Booking.business_id == business_id)
    expired = query.with_for_update(skip_locked=True).all()
    if not expired:
        return 0
    booking_ids = []
    for booking in expired:
        db.add(
            StatusEvent(
                business_id=booking.business_id,
                entity_type="booking",
                entity_id=booking.id,
                from_status=booking.status,
                to_status=BookingStatus.CANCELLED.value,
                actor_user_id=None,
                request_key="payment_expired",
            )
        )
        booking.status = BookingStatus.CANCELLED.value
        booking.payment_status = PaymentStatus.EXPIRED.value
        booking_ids.append(booking.id)
    db.query(Payment).filter(
        Payment.booking_id.in_(booking_ids), Payment.status.in_(OPEN_STATUSES)
    ).update({"status": "expired", "updated_at": moment}, synchronize_session=False)
    db.commit()
    return len(expired)


def booking_payment_view(db: Session, booking: Booking) -> dict:
    payment = (
        db.query(Payment)
        .filter_by(booking_id=booking.id)
        .order_by(Payment.created_at.desc())
        .first()
    )
    return {
        "payment_required_kzt": booking.payment_required_kzt,
        "payment_status": booking.payment_status,
        "payment_expires_at": booking.payment_expires_at,
        "paid_at": booking.paid_at,
        "payment_id": payment.id if payment else None,
        "payment_redirect_url": payment.redirect_url if payment else None,
    }


def init_for_booking(db: Session, business: Business, booking: Booking) -> Payment:
    if booking.status != BookingStatus.REQUESTED.value:
        raise HTTPException(409, "Эта запись уже не ждёт оплаты")
    if booking.payment_required_kzt <= 0:
        raise HTTPException(409, "Для этой записи оплата не требуется")
    if booking.payment_status == PaymentStatus.PAID.value:
        raise HTTPException(409, "Запись уже оплачена")
    moment = now()
    if booking.payment_expires_at is None or booking.payment_expires_at <= moment:
        raise HTTPException(409, "Время оплаты истекло. Выберите время заново")
    require_provider(business)

    payment = (
        db.query(Payment)
        .filter(Payment.booking_id == booking.id, Payment.status.in_(OPEN_STATUSES))
        .with_for_update()
        .first()
    )
    if payment and payment.status == "pending" and payment.redirect_url:
        return payment
    if payment is None:
        payment = Payment(
            business_id=business.id,
            booking_id=booking.id,
            amount_kzt=booking.payment_required_kzt,
            currency="KZT",
            test_mode=business.payment_test_mode,
        )
        db.add(payment)
        db.flush()

    if settings.payments_fake_enabled:
        payment.provider_payment_id = "fake-" + payment.id.hex[:24]
        payment.redirect_url = settings.web_origin.rstrip("/") + "/pay/" + str(payment.id)
        payment.status = "pending"
        payment.updated_at = moment
        db.commit()
        return payment

    if not business.payment_secret_enc:
        raise HTTPException(409, "Онлайн-оплата для этого заведения ещё не настроена")
    secret = decrypt_secret(business.payment_secret_enc)
    lifetime = int((booking.payment_expires_at - moment).total_seconds())
    params = {
        "pg_order_id": str(payment.id),
        "pg_amount": str(payment.amount_kzt),
        "pg_currency": payment.currency,
        "pg_description": (booking.service_name + " · " + business.name)[:1024],
        "pg_result_url": settings.callback_base + "/payments/freedompay/result",
        "pg_success_url": settings.web_origin.rstrip("/") + "/my-bookings?payment=success",
        "pg_failure_url": settings.web_origin.rstrip("/") + "/my-bookings?payment=failed",
        "pg_request_method": "POST",
        "pg_language": "ru",
        "pg_lifetime": str(max(60, min(604800, lifetime))),
    }
    if business.payment_test_mode:
        params["pg_testing_mode"] = "1"
    try:
        result = freedompay.init_payment(
            merchant_id=business.payment_merchant_id, secret=secret, params=params
        )
    except freedompay.FreedomPayError as exc:
        payment.status = "failed"
        payment.updated_at = moment
        db.commit()
        raise HTTPException(502, str(exc)) from exc
    payment.provider_payment_id = result.provider_payment_id
    payment.redirect_url = result.redirect_url
    payment.status = "pending"
    payment.updated_at = moment
    db.commit()
    return payment


def sanitize(params: dict[str, str]) -> dict[str, str]:
    keep = (
        "pg_result",
        "pg_payment_method",
        "pg_captured",
        "pg_payment_date",
        "pg_amount",
        "pg_currency",
        "pg_testing_mode",
        "pg_failure_code",
        "pg_failure_description",
    )
    return {key: params[key] for key in keep if key in params}


def _reject(db: Session, payment: Payment, reason: str) -> bool:
    payment.status = "mismatch"
    payment.updated_at = now()
    payment.raw_result = dict(payment.raw_result or {}, rejected_reason=reason)
    db.commit()
    return False


def apply_result(db: Session, params: dict[str, str]) -> bool:
    """Apply a signed result notification. False means ``rejected``.

    The caller answers the provider; a rejected successful payment is refunded
    by Freedom Pay when ``pg_can_reject=1``.
    """
    try:
        payment_id = UUID(params.get("pg_order_id", ""))
    except ValueError:
        raise HTTPException(404, "Платёж не найден") from None
    payment = db.query(Payment).filter_by(id=payment_id).with_for_update().first()
    if not payment:
        raise HTTPException(404, "Платёж не найден")
    business = db.query(Business).filter_by(id=payment.business_id).with_for_update().one()
    if not business.payment_secret_enc:
        raise HTTPException(409, "Платёжное подключение отключено")
    secret = decrypt_secret(business.payment_secret_enc)
    if not freedompay.verify_signature(
        CALLBACK_SCRIPT, params, secret, params.get("pg_sig")
    ):
        raise HTTPException(400, "Подпись уведомления не совпадает")

    payment.raw_result = sanitize(params)
    provider_id = params.get("pg_payment_id", "").strip()
    # The local simulator invents a synthetic provider id, so a real-looking id
    # from a signed test notification may replace it. Live mode stays strict.
    if (
        provider_id
        and not settings.payments_fake_enabled
        and payment.provider_payment_id not in (None, provider_id)
    ):
        return _reject(db, payment, "provider_payment_id")
    if provider_id:
        payment.provider_payment_id = provider_id

    outcome = params.get("pg_result")
    if outcome == "2":
        db.commit()
        return True
    if outcome == "0":
        if payment.status != "paid":
            payment.status = "failed"
            payment.updated_at = now()
        db.commit()
        return True
    if outcome != "1":
        raise HTTPException(400, "Неизвестный результат платежа")
    if payment.status == "paid":
        db.commit()
        return True
    if payment.status != "pending":
        return _reject(db, payment, "late_payment")

    booking = db.query(Booking).filter_by(id=payment.booking_id).with_for_update().one()
    if booking.status == BookingStatus.CANCELLED.value or (
        booking.payment_status != PaymentStatus.PENDING.value
    ):
        return _reject(db, payment, "booking_not_pending")
    if booking.payment_required_kzt != payment.amount_kzt:
        return _reject(db, payment, "booking_amount")
    try:
        amount = Decimal(str(params.get("pg_amount", "")))
    except InvalidOperation:
        return _reject(db, payment, "amount")
    if amount != Decimal(payment.amount_kzt) or params.get("pg_currency") != payment.currency:
        return _reject(db, payment, "amount_or_currency")
    test_mode = params.get("pg_testing_mode") == "1"
    if test_mode != bool(business.payment_test_mode) or test_mode != payment.test_mode:
        return _reject(db, payment, "mode")

    moment = now()
    payment.status = "paid"
    payment.updated_at = moment
    booking.payment_status = PaymentStatus.PAID.value
    booking.paid_at = moment
    db.commit()
    return True


def simulate(db: Session, payment: Payment, success: bool) -> Payment:
    if not settings.payments_fake_enabled:
        raise HTTPException(404, "Симулятор выключен")
    if payment.status not in OPEN_STATUSES:
        raise HTTPException(409, "Платёж уже завершён")
    booking = db.query(Booking).filter_by(id=payment.booking_id).with_for_update().one()
    if payment.provider_payment_id is None:
        payment.provider_payment_id = "fake-" + payment.id.hex[:24]
    if booking.payment_expires_at and booking.payment_expires_at <= now():
        raise HTTPException(409, "Время оплаты истекло")
    if success:
        payment.status = "paid"
        payment.raw_result = {"simulated": "1"}
        booking.payment_status = PaymentStatus.PAID.value
        booking.paid_at = now()
    else:
        payment.status = "failed"
        payment.raw_result = {"simulated": "0"}
    payment.updated_at = now()
    db.commit()
    return payment


def save_settings(db: Session, business: Business, payload) -> None:
    if payload.secret is not None:
        if payload.secret == "":
            business.payment_secret_enc = None
        else:
            business.payment_secret_enc = encrypt_secret(payload.secret)
    business.payment_merchant_id = payload.merchant_id
    business.payment_test_mode = payload.test_mode
    db.commit()


def settings_view(business: Business) -> dict:
    return {
        "provider": "freedompay",
        "merchant_id": business.payment_merchant_id,
        "test_mode": business.payment_test_mode,
        "configured": configured(business),
        "secret_set": bool(business.payment_secret_enc),
        "encryption_ready": settings.payments_ready,
    }


def hold_expiry() -> datetime:
    return now() + timedelta(minutes=settings.payment_hold_minutes)
