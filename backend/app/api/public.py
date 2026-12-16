from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.booking import available_starts
from app.catalog import find_business, quote
from app.company import photo_response, photo_url
from app.db import get_db
from app.models import BusinessHours, BusinessPhoto, Membership, Service
from app.payments import expire_overdue
from app.schemas import PublicBusinessView
from app.team import qualified
from app.templates import registration_templates

router = APIRouter()


@router.get("/public/templates")
def list_templates():
    return registration_templates()


@router.get("/public/businesses/{slug}", response_model=PublicBusinessView)
def public_business(slug: str, db: Session = Depends(get_db)):
    b = find_business(db, slug)
    services = (
        db.query(Service).filter_by(business_id=b.id, active=True).order_by(Service.name).all()
    )
    hours = (
        db.query(BusinessHours)
        .filter_by(business_id=b.id, active=True)
        .order_by(BusinessHours.weekday)
        .all()
    )
    owner_user_id = b.creator_id
    if owner_user_id is None:
        admin_membership = (
            db.query(Membership)
            .filter_by(business_id=b.id, role="admin")
            .order_by(Membership.id)
            .first()
        )
        if admin_membership is not None:
            owner_user_id = admin_membership.user_id
    return dict(
        id=b.id,
        name=b.name,
        slug=slug,
        owner_user_id=owner_user_id,
        mode=b.mode,
        timezone=b.timezone,
        address=b.address if b.mode == "at_business" else None,
        description=b.description,
        phone=b.phone,
        instagram=b.instagram,
        telegram=b.telegram,
        whatsapp=b.whatsapp,
        website=b.website,
        photo_url=photo_url(b, db.get(BusinessPhoto, b.id)),
        hours=[
            dict(weekday=row.weekday, opens_at=row.opens_at, closes_at=row.closes_at)
            for row in hours
        ],
        services=services,
    )


@router.get("/public/businesses/{slug}/photo")
def public_photo(slug: str, db: Session = Depends(get_db)):
    b = find_business(db, slug)
    return photo_response(db.get(BusinessPhoto, b.id))


@router.get("/public/businesses/{slug}/availability")
def availability(
    slug: str,
    day: date,
    service_id: UUID,
    addon_ids: list[UUID] = Query(default=[]),
    db: Session = Depends(get_db),
):
    b = find_business(db, slug)
    q = quote(db, b, service_id, addon_ids)
    expire_overdue(db, b.id)
    starts = {
        start
        for emp in qualified(db, b.id, service_id)
        for start in available_starts(db, b, q, emp.id, day)
    }
    return dict(
        timezone=b.timezone,
        date=day,
        service_id=service_id,
        addon_ids=addon_ids,
        slots=[dict(starts_at=start) for start in sorted(starts)],
        **vars(q),
    )
