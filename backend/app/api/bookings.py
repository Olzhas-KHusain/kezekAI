from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app import payments
from app.analytics import attribute
from app.api.deps import require_role
from app.db import get_db
from app.models import Booking, Business, User
from app.payments import expire_overdue
from app.reservations import reserve
from app.schemas import BookingInput, CustomerBooking, PaymentInitView
from app.security import current_user

router = APIRouter()


@router.post("/bookings", response_model=CustomerBooking, status_code=201)
def create_booking(
    request: Request, tasks: BackgroundTasks,
    payload: BookingInput,
    key: str = Header(alias="Idempotency-Key", min_length=8, max_length=120),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if user.role == "admin":
        from app.api.deps import get_admin_business
        business = get_admin_business(db, user)
        if business.slug != payload.business_slug:
            raise HTTPException(403, "Владелец может записаться только в своём бизнесе")
    else:
        require_role(user, "customer")
    booking = reserve(db, user, payload, key)
    attribute(tasks, request, user.id, booking.id)
    return booking


@router.get("/bookings/mine", response_model=list[CustomerBooking])
def my_bookings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "admin":
        require_role(user, "customer")
    expire_overdue(db)
    return (
        db.query(Booking)
        .filter_by(customer_user_id=user.id)
        .order_by(Booking.start_at.desc())
        .all()
    )


@router.post("/bookings/{booking_id}/payment", response_model=PaymentInitView)
def start_payment(
    booking_id: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_role(user, "customer")
    expire_overdue(db)
    booking = (
        db.query(Booking)
        .filter_by(id=booking_id, customer_user_id=user.id)
        .with_for_update()
        .first()
    )
    if not booking:
        raise HTTPException(404, "Запись не найдена")
    business = db.query(Business).filter_by(id=booking.business_id).with_for_update().one()
    payment = payments.init_for_booking(db, business, booking)
    return {
        "payment_id": payment.id,
        "booking_id": booking.id,
        "amount_kzt": payment.amount_kzt,
        "currency": payment.currency,
        "status": payment.status,
        "test_mode": payment.test_mode,
        "expires_at": booking.payment_expires_at,
        "redirect_url": payment.redirect_url,
    }


@router.post("/bookings/{booking_id}/cancel", response_model=CustomerBooking)
def customer_cancel(
    booking_id: UUID,
    key: str = Header(alias="Idempotency-Key", min_length=8, max_length=120),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    from app.models import Business
    from app.workflow import cancel

    if user.role != "admin":
        require_role(user, "customer")
    query = db.query(Booking).filter_by(id=booking_id, customer_user_id=user.id)
    bid = query.with_entities(Booking.business_id).scalar()
    if not bid:
        raise HTTPException(404, "Запись не найдена")
    db.query(Business).filter_by(id=bid).with_for_update().one()
    return cancel(db, user, query.with_for_update().one(), key)
