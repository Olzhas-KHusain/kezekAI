from urllib.parse import parse_qs
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app import payments
from app.api.deps import require_role
from app.config import settings
from app.db import get_db
from app.models import Booking, Payment, User
from app.schemas import PaymentSimulationInput, PaymentSimulationView
from app.security import current_user

router = APIRouter()
test_router = APIRouter()


@router.post("/payments/freedompay/result")
async def freedompay_result(request: Request, db: Session = Depends(get_db)):
    # Freedom Pay posts application/x-www-form-urlencoded. Parsing the body
    # directly avoids an extra multipart dependency in the runtime image.
    raw = (await request.body()).decode("utf-8", "replace")
    params = {key: values[-1] for key, values in parse_qs(raw, keep_blank_values=True).items()}
    accepted = payments.apply_result(db, params)
    return {"pg_status": "ok" if accepted else "rejected"}


@test_router.post(
    "/payments/{payment_id}/simulate", response_model=PaymentSimulationView
)
def simulate_payment(
    payment_id: UUID,
    payload: PaymentSimulationInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if not settings.payments_fake_enabled:
        raise HTTPException(404, "Симулятор платежей недоступен")
    require_role(user, "customer")
    payment = db.query(Payment).filter_by(id=payment_id).with_for_update().first()
    if not payment or not (
        db.query(Booking)
        .filter_by(id=payment.booking_id, customer_user_id=user.id)
        .first()
    ):
        raise HTTPException(404, "Платёж не найден")
    payment = payments.simulate(db, payment, payload.result == "success")
    booking = db.get(Booking, payment.booking_id)
    return {
        "payment_id": payment.id,
        "payment_status": payment.status,
        "booking_payment_status": booking.payment_status,
    }
