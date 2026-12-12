from datetime import date, datetime, time, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.booking import BUSINESS_TIMEZONE
from app.db import get_db
from app.models import Booking, Business, Job, Membership, User
from app.schemas import JobStatusInput
from app.security import current_user
from app.workflow import advance

router = APIRouter()


def assigned(db, user):
    require_role(user, "employee")
    return (
        db.query(Job, Booking)
        .join(Booking, (Job.booking_id == Booking.id) & (Job.business_id == Booking.business_id))
        .join(
            Membership,
            (Membership.user_id == Job.assigned_employee_user_id)
            & (Membership.business_id == Job.business_id),
        )
        .join(Business, Business.id == Job.business_id)
        .filter(
            Job.assigned_employee_user_id == user.id,
            Booking.employee_user_id == user.id,
            Membership.role == "employee",
            Business.active,
        )
    )


def card(job, b):
    return dict(
        id=job.id,
        booking_id=b.id,
        assigned_employee_user_id=job.assigned_employee_user_id,
        status=job.status,
        start_at=b.start_at.astimezone(BUSINESS_TIMEZONE),
        end_at=b.end_at.astimezone(BUSINESS_TIMEZONE),
        mode=b.mode,
        service_address=b.service_address,
        service_name=b.service_name,
        addon_names=[item.name for item in b.addons],
    )


@router.get("/employee/jobs")
def employee_jobs(
    day: date | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    start = datetime.combine(
        day or datetime.now(BUSINESS_TIMEZONE).date(), time.min, BUSINESS_TIMEZONE
    )
    rows = (
        assigned(db, user)
        .filter(
            Booking.start_at >= start,
            Booking.start_at < start + timedelta(days=1),
            Job.status != "cancelled",
        )
        .order_by(Booking.start_at)
    )
    return [card(job, b) for job, b in rows]


@router.post("/employee/jobs/{job_id}/status")
def update_job_status(
    job_id: UUID,
    payload: JobStatusInput,
    key: str = Header(alias="Idempotency-Key", min_length=8, max_length=120),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business_id = (
        assigned(db, user).with_entities(Job.business_id).filter(Job.id == job_id).scalar()
    )
    if not business_id:
        raise HTTPException(404, "Задание не найдено")
    db.query(Business).filter_by(id=business_id).with_for_update().one()
    pair = (
        assigned(db, user).filter(Job.id == job_id).with_for_update(of=[Booking, Job]).one_or_none()
    )
    if not pair:
        raise HTTPException(404, "Задание не найдено")
    job, b = pair
    advance(db, user, b, job, payload.status, key)
    return card(job, b)
