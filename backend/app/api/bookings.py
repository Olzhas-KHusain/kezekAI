from uuid import UUID
from fastapi import Depends, Header, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.booking import validate_requested_slot
from app.db import get_db
from app.models import Booking, BookingStatus, Business, Membership, Service, StatusEvent, User
from app.schemas import BookingInput, BookingView
from app.security import current_user
from fastapi import APIRouter
from app.api.deps import require_role


router = APIRouter()


@router.post("/bookings", response_model=BookingView, status_code=201)
def create_booking(
    payload: BookingInput,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_role(user, "customer")
    previous = db.query(Booking).filter_by(customer_user_id=user.id, idempotency_key=idempotency_key).first()
    if previous:
        return previous
    business = db.query(Business).filter_by(slug=payload.business_slug, active=True, published=True).first()
    service = db.query(Service).filter_by(id=payload.service_id, active=True).first()
    if business is None or service is None or service.business_id != business.id:
        raise HTTPException(status_code=404, detail="Бизнес или услуга не найдены")
    if not db.query(Membership).filter_by(
        business_id=business.id, user_id=payload.employee_user_id, role="employee"
    ).first():
        raise HTTPException(status_code=422, detail="Сотрудник не относится к этому бизнесу")
    start_at, end_at = validate_requested_slot(
        db, business, service, payload.employee_user_id, payload.starts_at
    )
    booking = Booking(
        business_id=business.id,
        customer_user_id=user.id,
        service_id=service.id,
        employee_user_id=payload.employee_user_id,
        start_at=start_at,
        end_at=end_at,
        buffer_minutes=service.buffer_minutes or 0,
        status=BookingStatus.REQUESTED.value,
        request_text=payload.request_text,
        idempotency_key=idempotency_key,
    )
    db.add(booking)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        previous = db.query(Booking).filter_by(customer_user_id=user.id, idempotency_key=idempotency_key).first()
        if previous:
            return previous
        raise HTTPException(status_code=409, detail="Время уже занято; выберите другой слот") from None
    db.refresh(booking)
    return booking


@router.get(f"/bookings/mine", response_model=list[BookingView])
def my_bookings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "customer")
    return db.query(Booking).filter_by(customer_user_id=user.id).order_by(Booking.start_at.desc()).all()


@router.post(f"/bookings/{{booking_id}}/cancel", response_model=BookingView)
def customer_cancel(booking_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "customer")
    booking = db.query(Booking).filter_by(id=booking_id, customer_user_id=user.id).with_for_update().one_or_none()
    if booking is None:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    if booking.status == BookingStatus.CANCELLED.value:
        return booking
    if booking.status not in [BookingStatus.REQUESTED.value, BookingStatus.CONFIRMED.value]:
        raise HTTPException(status_code=409, detail="Эту запись нельзя отменить")
    old_status = booking.status
    booking.status = BookingStatus.CANCELLED.value
    db.add(StatusEvent(
        business_id=booking.business_id,
        entity_type="booking",
        entity_id=booking.id,
        from_status=old_status,
        to_status=booking.status,
        actor_user_id=user.id,
        request_key=f"customer-cancel:{booking.id}",
    ))
    db.commit()
    db.refresh(booking)
    return booking
