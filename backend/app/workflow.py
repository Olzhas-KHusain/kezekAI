from fastapi import HTTPException

from app.early_slots import offer_earlier_slots
from app.integrations.notices import record_change
from app.models import Booking, Job, Payment, StatusEvent, User
from app.payments import expire_overdue
from app.reservations import candidates, replay


def event(db, obj, target, user, key):
    db.add(
        StatusEvent(
            business_id=obj.business_id,
            entity_type="job" if isinstance(obj, Job) else "booking",
            entity_id=obj.id,
            from_status=obj.status,
            to_status=target,
            actor_user_id=user.id,
            request_key=key,
        )
    )
    obj.status = target


def booking_for(db, business, bid):
    b = db.query(Booking).filter_by(id=bid, business_id=business.id).with_for_update().first()
    if not b:
        raise HTTPException(404, "Запись не найдена")
    return b


def job_for(db, b):
    return (
        db.query(Job)
        .filter_by(business_id=b.business_id, booking_id=b.id)
        .with_for_update()
        .one_or_none()
    )


def admin_view(db, b):
    job = job_for(db, b)
    b.job = job
    b.job_status = job.status if job else None
    b.customer_name = db.get(User, b.customer_user_id).name
    return b


def choices(db, business, b):
    job = job_for(db, b)
    if b.status != "requested" and not (
        b.status == "confirmed" and job and job.status == "assigned"
    ):
        raise HTTPException(409, "Назначение уже недоступно")
    return [
        dict(employee_user_id=u.id, name=u.name)
        for u in candidates(db, business, b.service_id, b, b.start_at, b.id)
    ]


def confirm(db, user, business, bid, employee_id, key):
    expire_overdue(db, business.id)
    b = booking_for(db, business, bid)
    prev, receipt = replay(db, user, key, "confirm", str(employee_id), bid)
    if prev:
        return admin_view(db, b)
    if b.status == "confirmed" and employee_id == b.employee_user_id:
        db.add(receipt)
        db.commit()
        return admin_view(db, b)
    if b.payment_required_kzt > 0 and b.payment_status != "paid":
        raise HTTPException(409, "Клиент ещё не оплатил запись")
    if b.status != "requested":
        raise HTTPException(409, "Подтверждение невозможно")
    if employee_id not in [x["employee_user_id"] for x in choices(db, business, b)]:
        raise HTTPException(409, "Сотрудник недоступен")
    b.employee_user_id = employee_id
    event(db, b, "confirmed", user, key)
    db.add(Job(business_id=b.business_id, booking_id=b.id, assigned_employee_user_id=employee_id))
    db.add(receipt)
    record_change(db, b, user, "confirmed")
    db.commit()
    return admin_view(db, b)


def reassign(db, user, business, bid, employee_id, key):
    b = booking_for(db, business, bid)
    job = job_for(db, b)
    prev, receipt = replay(db, user, key, "reassign", str(employee_id), bid)
    if prev:
        return admin_view(db, b)
    if b.status != "confirmed" or not job or job.status != "assigned":
        raise HTTPException(409, "Задание нельзя переназначить")
    if employee_id not in [x["employee_user_id"] for x in choices(db, business, b)]:
        raise HTTPException(409, "Сотрудник недоступен")
    if b.employee_user_id != employee_id:
        record_change(db, b, user, "reassigned")
    b.employee_user_id = job.assigned_employee_user_id = employee_id
    db.add(receipt)
    db.commit()
    return admin_view(db, b)


def cancel(db, user, b, key):
    job = job_for(db, b)
    prev, receipt = replay(db, user, key, "cancel", "", b.id)
    if prev:
        return b
    if b.status == "confirmed":
        if not job or job.status != "assigned":
            raise HTTPException(409, "Работа уже начата")
        event(db, job, "cancelled", user, key)
    elif b.status not in ("requested", "cancelled"):
        raise HTTPException(409, "Эту запись нельзя отменить")
    if b.status != "cancelled":
        event(db, b, "cancelled", user, key)
        record_change(db, b, user, "cancelled")
        db.flush()
        offer_earlier_slots(db, user, b)
        if b.payment_status == "pending":
            b.payment_status = "expired"
            db.query(Payment).filter(
                Payment.booking_id == b.id, Payment.status.in_(("created", "pending"))
            ).update({"status": "expired"}, synchronize_session=False)
    db.add(receipt)
    db.commit()
    return b


def advance(db, user, b, job, status, key):
    prev, receipt = replay(db, user, key, "advance", status, job.id)
    if prev:
        return
    if job.status != status:
        if b.status != "confirmed" or (job.status, status) not in [
            ("assigned", "in_progress"),
            ("in_progress", "completed"),
        ]:
            raise HTTPException(409, "Недопустимый переход статуса")
        event(db, job, status, user, key)
        record_change(db, b, user, status)
        if status == "completed":
            event(db, b, "completed", user, key)
    db.add(receipt)
    db.commit()
