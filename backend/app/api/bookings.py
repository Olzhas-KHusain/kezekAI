from uuid import UUID
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, Header
from app.api.deps import require_role
from app.db import get_db
from app.models import Booking, BookingStatus, StatusEvent, User
from app.reservations import reserve
from app.schemas import BookingInput, CustomerBooking
from app.security import current_user

router = APIRouter()


@router.post("/bookings", response_model=CustomerBooking, status_code=201)
def create_booking(payload: BookingInput,
                   key: str = Header(alias="Idempotency-Key", min_length=8,max_length=120),
                   user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "customer")
    return reserve(db,user,payload,key)


@router.get(f"/bookings/mine", response_model=list[CustomerBooking])
def my_bookings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "customer")
    return db.query(Booking).filter_by(customer_user_id=user.id).order_by(Booking.start_at.desc()).all()


@router.post(f"/bookings/{{booking_id}}/cancel", response_model=CustomerBooking)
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
