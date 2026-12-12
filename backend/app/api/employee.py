from uuid import UUID
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Booking, BookingStatus, Job, JobStatus, StatusEvent, User
from app.schemas import JobStatusInput, JobView
from app.security import current_user
from fastapi import APIRouter
from app.api.deps import require_role


router = APIRouter()


@router.get(f"/employee/jobs", response_model=list[JobView])
def employee_jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "employee")
    return (
        db.query(Job)
        .join(Booking, Booking.id == Job.booking_id)
        .filter(
            Job.assigned_employee_user_id == user.id,
            Booking.status == BookingStatus.CONFIRMED.value,
        )
        .order_by(Job.created_at.desc())
        .all()
    )


@router.post(f"/employee/jobs/{{job_id}}/status", response_model=JobView)
def update_job_status(
    job_id: UUID,
    payload: JobStatusInput,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_role(user, "employee")
    job = db.query(Job).filter_by(id=job_id, assigned_employee_user_id=user.id).with_for_update().one_or_none()
    if job is None:
        raise HTTPException(status_code=404, detail="Задание не найдено")
    if job.status == payload.status:
        return job
    allowed = {
        JobStatus.ASSIGNED.value: JobStatus.IN_PROGRESS.value,
        JobStatus.IN_PROGRESS.value: JobStatus.COMPLETED.value,
    }
    if allowed.get(job.status) != payload.status:
        raise HTTPException(status_code=409, detail="Недопустимый переход статуса задания")
    previous = job.status
    job.status = payload.status
    db.add(StatusEvent(
        business_id=job.business_id,
        entity_type="job",
        entity_id=job.id,
        from_status=previous,
        to_status=job.status,
        actor_user_id=user.id,
        request_key=idempotency_key,
    ))
    if job.status == JobStatus.COMPLETED.value:
        booking = db.query(Booking).filter_by(id=job.booking_id, business_id=job.business_id).with_for_update().one()
        if booking.status != BookingStatus.CONFIRMED.value:
            raise HTTPException(status_code=409, detail="Связанная запись не подтверждена")
        booking.status = BookingStatus.COMPLETED.value
        db.add(StatusEvent(
            business_id=booking.business_id,
            entity_type="booking",
            entity_id=booking.id,
            from_status=BookingStatus.CONFIRMED.value,
            to_status=BookingStatus.COMPLETED.value,
            actor_user_id=user.id,
            request_key=f"job-completed:{job.id}",
        ))
    db.commit()
    db.refresh(job)
    return job
