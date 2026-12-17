from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.company import photo_url
from app.models import Business, BusinessHours, Membership, User
from app.security import hash_password


def profile(business, photo=None):
    return dict(
        id=business.id,
        name=business.name,
        slug=business.slug,
        mode=business.mode,
        address=business.address,
        timezone=business.timezone,
        published=business.published,
        booking_path="/book/" + business.slug,
        description=business.description,
        phone=business.phone,
        instagram=business.instagram,
        telegram=business.telegram,
        whatsapp=business.whatsapp,
        website=business.website,
        photo_url=photo_url(business, photo, admin=True),
    )


def validate_hours(rows):
    seen = set()
    for row in rows:
        key = getattr(row, "employee_user_id", None), row.weekday
        if (
            key in seen
            or row.opens_at >= row.closes_at
            or any(t.tzinfo or t.second or t.microsecond for t in (row.opens_at, row.closes_at))
        ):
            raise HTTPException(422, "Проверьте часы работы и повторяющиеся дни")
        seen.add(key)


def register_owner(db, data, *, synthetic=False):
    validate_hours(data.business_hours)
    user = User(
        email=str(data.email).lower(),
        name=data.name,
        password_hash=hash_password(data.password),
        role="admin",
        analytics_origin="TEST/SYNTHETIC" if synthetic else "UNKNOWN",
    )
    business = Business(
        name=data.business_name,
        slug=data.slug,
        mode=data.mode,
        address=data.address if data.mode == "at_business" else None,
    )
    try:
        db.add_all([user, business])
        db.flush()
        business.creator_id = user.id
        business.created_at = user.created_at
        db.add(Membership(business_id=business.id, user_id=user.id, role="admin"))
        for row in data.business_hours:
            db.add(BusinessHours(business_id=business.id, **row.model_dump()))
        if data.template:
            from app.catalog import save_service
            from app.schemas import ServiceInput
            from app.templates import registration_templates

            template = next(t for t in registration_templates() if t["key"] == data.template)
            for row in template["services"]:
                save_service(db, business.id, ServiceInput(**row))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if exc.orig.sqlstate == "23505":
            raise HTTPException(409, "Почта или адрес страницы уже заняты") from None
        raise
    return user
