from datetime import date, datetime, timedelta
from uuid import UUID

import httpx
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.booking import BUSINESS_TIMEZONE, available_starts, validate_requested_slot
from app.config import settings
from app.db import SessionLocal, get_db, initialize_database
from app.models import (
    Booking,
    BookingStatus,
    Business,
    BusinessHours,
    EmployeeHours,
    Job,
    JobStatus,
    Membership,
    NotificationOutbox,
    Service,
    StatusEvent,
    User,
)
from app.schemas import (
    BookingInput,
    BookingView,
    ConfirmInput,
    EmployeeInput,
    HoursInput,
    JobStatusInput,
    JobView,
    LoginInput,
    PublicBusinessView,
    RecommendationInput,
    RecommendationView,
    RegisterInput,
    ServiceInput,
    ServiceView,
    SessionView,
    UserView,
)
from app.security import business_membership, create_access_token, current_user, hash_password, verify_password


API_PREFIX = "/api/v1"
app = FastAPI(title="KezekAI API", version="0.1.0", openapi_version="3.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)


@app.on_event("startup")
def on_startup():
    initialize_database()


@app.get("/health")
def health():
    return {"status": "ok"}


def user_view(db: Session, user: User) -> UserView:
    membership = db.query(Membership).filter_by(user_id=user.id).first()
    return UserView(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        business_id=membership.business_id if membership else None,
    )


def require_role(user: User, role: str):
    if user.role != role:
        raise HTTPException(status_code=403, detail="Недостаточно прав")


def get_admin_business(db: Session, user: User) -> Business:
    require_role(user, "admin")
    membership = db.query(Membership).filter_by(user_id=user.id, role="admin").first()
    if membership is None:
        raise HTTPException(status_code=403, detail="Не найден бизнес администратора")
    business = db.get(Business, membership.business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Бизнес не найден")
    return business


def make_session_response(user: User, db: Session, response: Response) -> SessionView:
    token = create_access_token(user.id)
    response.set_cookie(
        key="kezekai_session",
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.access_token_minutes * 60,
        path="/",
    )
    return SessionView(user=user_view(db, user))


@app.post(f"{API_PREFIX}/auth/register", response_model=SessionView, status_code=201)
def register(payload: RegisterInput, response: Response, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    if db.query(User).filter_by(email=email).first():
        raise HTTPException(status_code=409, detail="Аккаунт с такой почтой уже существует")
    user = User(email=email, name=payload.name.strip(), password_hash=hash_password(payload.password), role="customer")
    db.add(user)
    db.commit()
    db.refresh(user)
    return make_session_response(user, db, response)


@app.post(f"{API_PREFIX}/auth/token", response_model=SessionView)
def login(payload: LoginInput, response: Response, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    user = db.query(User).filter_by(email=email, active=True).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Почта или пароль неверны")
    return make_session_response(user, db, response)


@app.post(f"{API_PREFIX}/auth/logout")
def logout(response: Response):
    response.delete_cookie(key="kezekai_session", path="/", httponly=True, secure=settings.cookie_secure, samesite="lax")
    return {"status": "signed_out"}


@app.get(f"{API_PREFIX}/auth/me", response_model=UserView)
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_view(db, user)


def public_business_view(db: Session, business: Business):
    services = (
        db.query(Service)
        .filter_by(business_id=business.id, active=True)
        .order_by(Service.name)
        .all()
    )
    return PublicBusinessView(
        id=business.id,
        name=business.name,
        slug=business.slug,
        timezone=business.timezone,
        address=business.address,
        services=[ServiceView.model_validate(service) for service in services],
    )


@app.get(f"{API_PREFIX}/public/businesses/{{slug}}", response_model=PublicBusinessView)
def public_business(slug: str, db: Session = Depends(get_db)):
    business = db.query(Business).filter_by(slug=slug, active=True).first()
    if business is None:
        raise HTTPException(status_code=404, detail="Страница записи не найдена")
    return public_business_view(db, business)


@app.get(f"{API_PREFIX}/public/businesses/{{slug}}/availability")
def availability(slug: str, service_id: UUID, day: date, db: Session = Depends(get_db)):
    business = db.query(Business).filter_by(slug=slug, active=True).first()
    service = db.query(Service).filter_by(id=service_id, active=True).first()
    if business is None or service is None or service.business_id != business.id:
        raise HTTPException(status_code=404, detail="Услуга или страница не найдена")
    employee_ids = [
        row[0]
        for row in db.query(Membership.user_id)
        .filter_by(business_id=business.id, role="employee")
        .all()
    ]
    slots = []
    for employee_id in employee_ids:
        for starts_at in available_starts(db, business, service, employee_id, day):
            slots.append({"employee_user_id": employee_id, "starts_at": starts_at})
    return {"timezone": BUSINESS_TIMEZONE.key, "service_id": service.id, "date": day, "slots": slots}


@app.post(f"{API_PREFIX}/public/businesses/{{slug}}/recommendations", response_model=RecommendationView)
def recommend(slug: str, payload: RecommendationInput, db: Session = Depends(get_db)):
    business = db.query(Business).filter_by(slug=slug, active=True).first()
    if business is None:
        raise HTTPException(status_code=404, detail="Страница записи не найдена")
    services = db.query(Service).filter_by(business_id=business.id, active=True).all()
    words = {part.casefold() for part in payload.request_text.split() if len(part) > 2}
    service_rank = sorted(
        services,
        key=lambda service: sum(
            word in f"{service.name} {service.description or ''}".casefold() for word in words
        ),
        reverse=True,
    )
    employees = [
        row[0]
        for row in db.query(Membership.user_id)
        .filter_by(business_id=business.id, role="employee")
        .all()
    ]
    candidates = []
    first_day = payload.preferred_date or datetime.now(BUSINESS_TIMEZONE).date()
    for service in service_rank[:3]:
        for offset in range(14):
            day = first_day + timedelta(days=offset)
            found = next(
                (
                    (employee_id, starts_at)
                    for employee_id in employees
                    for starts_at in available_starts(db, business, service, employee_id, day)
                ),
                None,
            )
            if found:
                _employee_id, starts_at = found
                candidates.append(
                    {
                        "service_id": service.id,
                        "service_name": service.name,
                        "starts_at": starts_at,
                        "reason": "Подбор по совпадению запроса с услугой и первой свободной датой",
                    }
                )
                break
    return {"source": "deterministic_fallback", "candidates": candidates}


@app.post(f"{API_PREFIX}/bookings", response_model=BookingView, status_code=201)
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
    business = db.query(Business).filter_by(slug=payload.business_slug, active=True).first()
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


@app.get(f"{API_PREFIX}/bookings/mine", response_model=list[BookingView])
def my_bookings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_role(user, "customer")
    return db.query(Booking).filter_by(customer_user_id=user.id).order_by(Booking.start_at.desc()).all()


@app.post(f"{API_PREFIX}/bookings/{{booking_id}}/cancel", response_model=BookingView)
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


@app.get(f"{API_PREFIX}/admin/business")
def admin_business(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return {"id": business.id, "name": business.name, "slug": business.slug, "address": business.address}


@app.get(f"{API_PREFIX}/admin/bookings", response_model=list[BookingView])
def admin_bookings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return db.query(Booking).filter_by(business_id=business.id).order_by(Booking.start_at).all()


@app.get(f"{API_PREFIX}/admin/services", response_model=list[ServiceView])
def admin_services(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return db.query(Service).filter_by(business_id=business.id).order_by(Service.name).all()


@app.post(f"{API_PREFIX}/admin/services", response_model=ServiceView, status_code=201)
def create_service(
    payload: ServiceInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    service = Service(
        business_id=business.id,
        name=payload.name,
        description=payload.description,
        duration_minutes=payload.duration_minutes,
        buffer_minutes=payload.buffer_minutes,
    )
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@app.get(f"{API_PREFIX}/admin/team")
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
        {"id": member.id, "name": member.name, "email": member.email, "role": role}
        for member, role in rows
    ]


@app.post(f"{API_PREFIX}/admin/team", status_code=201)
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
    db.commit()
    db.refresh(employee)
    return {"id": employee.id, "name": employee.name, "email": employee.email, "role": employee.role}


@app.get(f"{API_PREFIX}/admin/hours")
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


@app.put(f"{API_PREFIX}/admin/hours")
def replace_hours(
    payload: HoursInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    if any(entry.opens_at >= entry.closes_at for entry in payload.business_hours + payload.employee_hours):
        raise HTTPException(status_code=422, detail="Время закрытия должно быть позже открытия")
    employee_ids = {
        row[0] for row in db.query(Membership.user_id).filter_by(business_id=business.id, role="employee").all()
    }
    if any(entry.employee_user_id not in employee_ids for entry in payload.employee_hours):
        raise HTTPException(status_code=422, detail="Расписание содержит сотрудника другого бизнеса")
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


@app.post(f"{API_PREFIX}/admin/bookings/{{booking_id}}/confirm", response_model=BookingView)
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


@app.post(f"{API_PREFIX}/admin/bookings/{{booking_id}}/cancel", response_model=BookingView)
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


@app.get(f"{API_PREFIX}/employee/jobs", response_model=list[JobView])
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


@app.post(f"{API_PREFIX}/employee/jobs/{{job_id}}/status", response_model=JobView)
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


@app.get(f"{API_PREFIX}/admin/integrations")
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


def send_telegram_notification(booking_id: UUID):
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return
    db = SessionLocal()
    try:
        outbox = db.query(NotificationOutbox).filter_by(booking_id=booking_id, provider="telegram").first()
        booking = db.get(Booking, booking_id)
        if outbox is None or booking is None:
            return
        service = db.get(Service, booking.service_id)
        business = db.get(Business, booking.business_id)
        message = (
            f"Новая запись: {service.name if service else 'Услуга'}\n"
            f"{booking.start_at.astimezone(BUSINESS_TIMEZONE).strftime('%d.%m.%Y %H:%M')} · {business.name if business else 'KezekAI'}"
        )
        response = httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
            json={"chat_id": settings.telegram_chat_id, "text": message},
            timeout=5.0,
        )
        response.raise_for_status()
        outbox.state = "sent"
    except Exception:
        if "outbox" in locals() and outbox is not None:
            outbox.state = "failed"
            outbox.attempts += 1
    finally:
        db.commit()
        db.close()
