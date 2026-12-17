from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import payments
from app import workflow as flow
from app.api.deps import get_admin_business
from app.catalog import save_service
from app.company import decode_photo, photo_response
from app.config import settings
from app.db import get_db
from app.models import (
    Booking,
    BusinessHours,
    BusinessPhoto,
    EmployeeHours,
    Membership,
    Service,
    User,
    now_utc,
)
from app.onboarding import profile, validate_hours
from app.payments import expire_overdue
from app.schemas import (
    AdminClientView,
    BookingView,
    BusinessInput,
    ConfirmInput,
    EmployeeInput,
    HoursInput,
    PaymentSettingsInput,
    PhotoInput,
    PaymentSettingsView,
    QualificationInput,
    ServiceInput,
    ServiceView,
)
from app.security import business_membership, current_user, hash_password
from app.team import member, publish, set_services

router = APIRouter()


@router.get("/admin/business")
def admin_business(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return profile(business, db.get(BusinessPhoto, business.id))


@router.put("/admin/business")
def update_profile(
    payload: BusinessInput, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    business = get_admin_business(db, user)
    business.name = payload.name
    business.address = payload.address if payload.mode == "at_business" else None
    business.mode = payload.mode
    business.description = payload.description
    business.phone = payload.phone
    business.instagram = payload.instagram
    business.telegram = payload.telegram
    business.whatsapp = payload.whatsapp
    business.website = payload.website
    db.commit()
    return profile(business, db.get(BusinessPhoto, business.id))


@router.post("/admin/business/photo")
def upload_photo(
    payload: PhotoInput, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    raw, content_type = decode_photo(payload)
    photo = db.get(BusinessPhoto, business.id)
    if photo:
        photo.data = raw
        photo.content_type = content_type
        photo.updated_at = now_utc()
    else:
        photo = BusinessPhoto(business_id=business.id, content_type=content_type, data=raw)
        db.add(photo)
    db.commit()
    db.refresh(photo)
    return profile(business, photo)


@router.get("/admin/business/photo")
def admin_photo(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return photo_response(db.get(BusinessPhoto, business.id))


@router.delete("/admin/business/photo")
def delete_photo(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    photo = db.get(BusinessPhoto, business.id)
    if photo:
        db.delete(photo)
        db.commit()
    return profile(business, None)


@router.get("/admin/bookings", response_model=list[BookingView])
def admin_bookings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    expire_overdue(db, business.id)
    return [
        flow.admin_view(db, b)
        for b in db.query(Booking)
        .filter_by(business_id=business.id)
        .order_by(Booking.start_at)
        .all()
    ]


@router.get("/admin/clients", response_model=list[AdminClientView])
def admin_clients(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    expire_overdue(db, business.id)
    rows = (
        db.execute(
            text(
                """
                SELECT u.id AS user_id, u.name, u.email,
                       count(*) AS visits_total,
                       count(*) FILTER (WHERE b.status='completed') AS visits_completed,
                       count(*) FILTER (WHERE b.status='cancelled') AS visits_cancelled,
                       COALESCE(sum(b.total_price_kzt)
                           FILTER (WHERE b.status='completed'), 0) AS total_spent_kzt,
                       max(b.start_at) FILTER (WHERE b.status='completed') AS last_visit_at,
                       min(b.start_at) FILTER (
                           WHERE b.status IN ('requested', 'confirmed') AND b.start_at > now()
                       ) AS next_visit_at
                FROM bookings b
                JOIN users u ON u.id=b.customer_user_id
                WHERE b.business_id=:bid
                GROUP BY u.id, u.name, u.email
                ORDER BY last_visit_at DESC NULLS LAST, u.name, u.id
            """
            ),
            {"bid": business.id},
        )
        .mappings()
        .all()
    )
    return [dict(row) for row in rows]


@router.get("/admin/clients/{customer_id}/bookings", response_model=list[BookingView])
def admin_client_history(
    customer_id: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    expire_overdue(db, business.id)
    return [
        flow.admin_view(db, b)
        for b in db.query(Booking)
        .filter_by(business_id=business.id, customer_user_id=customer_id)
        .order_by(Booking.start_at.desc(), Booking.id.desc())
        .all()
    ]


@router.get("/admin/business/payments", response_model=PaymentSettingsView)
def payment_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return payments.settings_view(business)


@router.put("/admin/business/payments", response_model=PaymentSettingsView)
def update_payment_settings(
    payload: PaymentSettingsInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    payments.save_settings(db, business, payload)
    return payments.settings_view(business)


@router.get("/admin/services", response_model=list[ServiceView])
def admin_services(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    return db.query(Service).filter_by(business_id=business.id).order_by(Service.name).all()


@router.post("/admin/services", response_model=ServiceView, status_code=201)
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
def edit_service(
    service_id: UUID,
    payload: ServiceInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    service = save_service(db, business.id, payload, service_id)
    db.commit()
    return service


@router.get("/admin/team")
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
    return [member(db, business.id, actor) for actor, role in rows]


@router.post("/admin/team", status_code=201)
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
def qualifications(
    employee_user_id: UUID,
    payload: QualificationInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    set_services(db, business.id, employee_user_id, payload.service_ids)
    db.commit()
    return member(db, business.id, db.get(User, employee_user_id))


@router.post("/admin/business/publish")
def publish_business(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    publish(db, business)
    return profile(business, db.get(BusinessPhoto, business.id))


@router.get("/admin/hours")
def admin_hours(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    business_hours = db.query(BusinessHours).filter_by(business_id=business.id).all()
    employee_hours = db.query(EmployeeHours).filter_by(business_id=business.id).all()
    return {
        "timezone": business.timezone,
        "business_hours": [
            {"weekday": row.weekday, "opens_at": row.opens_at, "closes_at": row.closes_at}
            for row in business_hours
        ],
        "employee_hours": [
            {
                "employee_user_id": row.employee_user_id,
                "weekday": row.weekday,
                "opens_at": row.opens_at,
                "closes_at": row.closes_at,
            }
            for row in employee_hours
        ],
    }


@router.put("/admin/hours")
def replace_hours(
    payload: HoursInput,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    business = get_admin_business(db, user)
    business_membership(db, user, business.id, "admin")
    validate_hours(payload.business_hours + payload.employee_hours)
    if any(
        entry.opens_at >= entry.closes_at
        for entry in payload.business_hours + payload.employee_hours
    ):
        raise HTTPException(status_code=422, detail="Время закрытия должно быть позже открытия")
    employee_ids = {
        row[0]
        for row in db.query(Membership.user_id)
        .filter_by(business_id=business.id, role="employee")
        .all()
    }
    if any(entry.employee_user_id not in employee_ids for entry in payload.employee_hours):
        raise HTTPException(
            status_code=404, detail="Расписание содержит сотрудника другого бизнеса"
        )
    db.query(BusinessHours).filter_by(business_id=business.id).delete()
    db.query(EmployeeHours).filter_by(business_id=business.id).delete()
    db.add_all(
        [
            BusinessHours(
                business_id=business.id,
                weekday=entry.weekday,
                opens_at=entry.opens_at,
                closes_at=entry.closes_at,
            )
            for entry in payload.business_hours
        ]
    )
    db.add_all(
        [
            EmployeeHours(
                business_id=business.id,
                employee_user_id=entry.employee_user_id,
                weekday=entry.weekday,
                opens_at=entry.opens_at,
                closes_at=entry.closes_at,
            )
            for entry in payload.employee_hours
        ]
    )
    db.commit()
    return {"status": "updated", "timezone": business.timezone}


@router.get("/admin/bookings/{booking_id}/candidates")
def candidates(booking_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    return flow.choices(db, business, flow.booking_for(db, business, booking_id))


@router.post("/admin/bookings/{booking_id}/confirm", response_model=BookingView)
def confirm_booking(
    booking_id: UUID,
    payload: ConfirmInput,
    key: str = Header(alias="Idempotency-Key", min_length=8, max_length=120),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return flow.confirm(
        db, user, get_admin_business(db, user), booking_id, payload.employee_user_id, key
    )


@router.get("/admin/integrations")
def integrations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    business = get_admin_business(db, user)
    return dict(
        whatsapp="configured" if settings.whatsapp_enabled else "not_configured",
        telegram="configured" if settings.telegram_enabled else "not_configured",
        email="configured" if settings.resend_enabled else "not_configured",
        payments=(
            "configured"
            if settings.payments_ready and payments.configured(business)
            else "not_configured"
        ),
        calendar="not_configured",
        maps="not_configured",
    )


@router.post("/admin/bookings/{booking_id}/reassign", response_model=BookingView)
def reassign(
    booking_id: UUID,
    payload: ConfirmInput,
    key: str = Header(alias="Idempotency-Key", min_length=8, max_length=120),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    return flow.reassign(
        db, user, get_admin_business(db, user), booking_id, payload.employee_user_id, key
    )


@router.post("/admin/bookings/{booking_id}/cancel", response_model=BookingView)
def cancel_booking(
    booking_id: UUID,
    key: str = Header(alias="Idempotency-Key", min_length=8, max_length=120),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    b = flow.booking_for(db, get_admin_business(db, user), booking_id)
    return flow.admin_view(db, flow.cancel(db, user, b, key))
