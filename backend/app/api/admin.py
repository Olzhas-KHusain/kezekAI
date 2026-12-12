from app.team import member, publish, set_services
from app.onboarding import validate_hours
from app.schemas import QualificationInput
from app.catalog import save_service
from app.onboarding import profile
from app.schemas import BusinessInput
from uuid import UUID
from fastapi import BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from app.booking import BUSINESS_TIMEZONE, available_starts
from app.config import settings
from app.db import get_db
from app.models import Booking, BookingStatus, BusinessHours, EmployeeHours, Job, JobStatus, Membership, NotificationOutbox, Service, StatusEvent, User
from app.schemas import BookingView, ConfirmInput, EmployeeInput, HoursInput, ServiceInput, ServiceView
from app.security import business_membership, current_user, hash_password
from fastapi import APIRouter
from app.api.deps import get_admin_business
from app.integrations.telegram import send_telegram_notification


router = APIRouter()


@router.get(f"/admin/business")
def admin_business(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return profile(business)


@router.put("/admin/business")
def update_profile(payload: BusinessInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business.name = payload.name
    business.address = payload.address if payload.mode == "at_business" else None
    business.mode = payload.mode
    db.commit()
    return profile(business)


@router.get(f"/admin/bookings", response_model=list[BookingView])
def admin_bookings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return db.query(Booking).filter_by(business_id=business.id).order_by(Booking.start_at).all()


@router.get(f"/admin/services", response_model=list[ServiceView])
def admin_services(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return db.query(Service).filter_by(business_id=business.id).order_by(Service.name).all()


@router.post(f"/admin/services", response_model=ServiceView, status_code=201)
def create_service(
    payload: ServiceInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    service = save_service(db, business.id, payload)
    db.commit()
    return service


@router.put("/admin/services/{service_id}", response_model=ServiceView)
def edit_service(service_id: UUID, payload: ServiceInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    service = save_service(db, business.id, payload, service_id)
    db.commit()
    return service


@router.get(f"/admin/team")
def admin_team(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    rows = (
        db.query(User, Membership.role)
        .join(Membership, Membership.user_id == User.id)
        .filter(Membership.business_id == business.id, Membership.role.in_(["employee", "admin"]))
        .order_by(Membership.role, User.name)
        .all()
    )
    return [
        member(db, business.id, actor) for actor, role in rows
    ]


@router.post(f"/admin/team", status_code=201)
def add_employee(
    payload: EmployeeInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    email = str(payload.email).strip().lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(status_code=409, detail="Аккаунт с такой почтой уже существует")
    employee = User(
        email=email,
        name=payload.name.strip(),
        password_hash=hash_password(payload.temporary_password),
        role="employee",
    )
    db.add(employee)
    db.flush()
    db.add(Membership(business_id=business.id, user_id=employee.id, role="employee"))
    db.flush()
    set_services(db, business.id, employee.id, payload.service_ids)
    db.commit()
    return member(db, business.id, employee)


@router.put("/admin/team/{employee_user_id}/services")
def qualifications(employee_user_id: UUID, payload: QualificationInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    set_services(db, business.id, employee_user_id, payload.service_ids)
    db.commit()
    return member(db, business.id, db.get(User, employee_user_id))


@router.post("/admin/business/publish")
def publish_business(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    publish(db, business)
    return profile(business)


@router.get(f"/admin/hours")
def admin_hours(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    business_hours = db.query(BusinessHours).filter_by(business_id=business.id).all()
    employee_hours = db.query(EmployeeHours).filter_by(business_id=business.id).all()
    return {
        "timezone": business.timezone,
        "business_hours": [{"weekday": row.weekday, "opens_at": row.opens_at, "closes_at": row.closes_at} for row in business_hours],
        "employee_hours": [{"employee_user_id": row.employee_user_id, "weekday": row.weekday, "opens_at": row.opens_at, "closes_at": row.closes_at} for row in employee_hours],
    }


@router.put(f"/admin/hours")
def replace_hours(
    payload: HoursInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    validate_hours(payload.business_hours + payload.employee_hours)
    if any(entry.opens_at >= entry.closes_at for entry in payload.business_hours + payload.employee_hours):
        raise HTTPException(status_code=422, detail="Время закрытия должно быть позже открытия")
    employee_ids = {
        row[0] for row in db.query(Membership.user_id).filter_by(business_id=business.id, role="employee").all()
    }
    if any(entry.employee_user_id not in employee_ids for entry in payload.employee_hours):
        raise HTTPException(status_code=404, detail="Расписание содержит сотрудника другого бизнеса")
    db.query(BusinessHours).filter_by(business_id=business.id).delete()
    db.query(EmployeeHours).filter_by(business_id=business.id).delete()
    db.add_all([
        BusinessHours(business_id=business.id, weekday=entry.weekday, opens_at=entry.opens_at, closes_at=entry.closes_at)
        for entry in payload.business_hours
    ])
    db.add_all([
        EmployeeHours(business_id=business.id, employee_user_id=entry.employee_user_id, weekday=entry.weekday,
                      opens_at=entry.opens_at, closes_at=entry.closes_at)
        for entry in payload.employee_hours
    ])
    db.commit()
    return {"status": "updated", "timezone": business.timezone}


@router.post(f"/admin/bookings/{{booking_id}}/confirm", response_model=BookingView)
def confirm_booking(
    booking_id: UUID,
    payload: ConfirmInput,
    background_tasks: BackgroundTasks,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    booking = db.query(Booking).filter_by(id=booking_id, business_id=business.id).with_for_update().one_or_none()
    if booking is None:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    job = db.query(Job).filter_by(booking_id=booking.id).first()
    if booking.status == BookingStatus.CONFIRMED.value and job is not None:
        return booking
    if booking.status != BookingStatus.REQUESTED.value:
        raise HTTPException(status_code=409, detail="Недопустимый переход статуса записи")
    if not db.query(Membership).filter_by(
        business_id=business.id, user_id=payload.employee_user_id, role="employee"
    ).first():
        raise HTTPException(status_code=422, detail="Сотрудник не относится к этому бизнесу")
    if payload.employee_user_id != booking.employee_user_id:
        service = db.get(Service, booking.service_id)
        day = booking.start_at.astimezone(BUSINESS_TIMEZONE).date()
        candidate_slots = available_starts(db, business, service, payload.employee_user_id, day)
        if not any(abs((slot - booking.start_at).total_seconds()) < 1 for slot in candidate_slots):
            raise HTTPException(status_code=409, detail="У выбранного сотрудника это время уже занято")
    previous = booking.status
    booking.employee_user_id = payload.employee_user_id
    booking.status = BookingStatus.CONFIRMED.value
    job = Job(
        business_id=business.id,
        booking_id=booking.id,
        assigned_employee_user_id=payload.employee_user_id,
        status=JobStatus.ASSIGNED.value,
    )
    db.add(job)
    db.add(NotificationOutbox(business_id=business.id, booking_id=booking.id))
    db.add(StatusEvent(
        business_id=business.id,
        entity_type="booking",
        entity_id=booking.id,
        from_status=previous,
        to_status=booking.status,
        actor_user_id=user.id,
        request_key=f"admin-confirm:{booking.id}",
    ))
    db.commit()
    db.refresh(booking)
    background_tasks.add_task(send_telegram_notification, booking.id)
    return booking


@router.post(f"/admin/bookings/{{booking_id}}/cancel", response_model=BookingView)
def admin_cancel(booking_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    booking = db.query(Booking).filter_by(id=booking_id, business_id=business.id).with_for_update().one_or_none()
    if booking is None:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    if booking.status == BookingStatus.CANCELLED.value:
        return booking
    if booking.status != BookingStatus.REQUESTED.value and booking.status != BookingStatus.CONFIRMED.value:
        raise HTTPException(status_code=409, detail="Эту запись нельзя отменить")
    previous = booking.status
    booking.status = BookingStatus.CANCELLED.value
    db.add(StatusEvent(
        business_id=business.id,
        entity_type="booking",
        entity_id=booking.id,
        from_status=previous,
        to_status=BookingStatus.CANCELLED.value,
        actor_user_id=user.id,
        request_key=f"admin-cancel:{booking.id}",
    ))
    db.commit()
    db.refresh(booking)
    return booking


@router.get(f"/admin/integrations")
def integration_status(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    telegram_ready = bool(settings.telegram_bot_token and settings.telegram_chat_id)
    return {
        "telegram": "configured" if telegram_ready else "not_configured",
        "calendar": "not_configured",
        "maps": "not_configured",
        "ai": "not_configured",
    }
