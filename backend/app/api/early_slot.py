from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import early_slots
from app.api.deps import require_role
from app.db import get_db
from app.models import User
from app.schemas import CustomerBooking
from app.security import current_user

router = APIRouter()


def customer_or_admin(user: User) -> None:
    if user.role != "admin":
        require_role(user, "customer")


@router.get("/early-slot")
def early_slot_state(
    user: User = Depends(current_user), db: Session = Depends(get_db)
):
    customer_or_admin(user)
    return early_slots.state(db, user)


@router.put("/bookings/{booking_id}/early-slot")
def enable_early_slot(
    booking_id: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    customer_or_admin(user)
    return early_slots.enable(db, user, booking_id)


@router.delete("/bookings/{booking_id}/early-slot")
def disable_early_slot(
    booking_id: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    customer_or_admin(user)
    return early_slots.disable(db, user, booking_id)


@router.post("/early-slot/offers/{offer_id}/accept", response_model=CustomerBooking)
def accept_early_slot_offer(
    offer_id: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    customer_or_admin(user)
    return early_slots.accept(db, user, offer_id)


@router.post("/early-slot/offers/{offer_id}/decline")
def decline_early_slot_offer(
    offer_id: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    customer_or_admin(user)
    return early_slots.decline(db, user, offer_id)
