from datetime import date, datetime, timedelta
from uuid import UUID
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from app.booking import BUSINESS_TIMEZONE, available_starts
from app.db import get_db
from app.models import Business, Membership, Service
from app.schemas import PublicBusinessView, RecommendationInput, RecommendationView, ServiceView
from fastapi import APIRouter


router = APIRouter()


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
        mode=business.mode,
        address=business.address if business.mode == "at_business" else None,
        services=[ServiceView.model_validate(service) for service in services],
    )


@router.get(f"/public/businesses/{{slug}}", response_model=PublicBusinessView)
def public_business(slug: str, db: Session = Depends(get_db)):
    business = db.query(Business).filter_by(slug=slug, active=True, published=True).first()
    if business is None:
        raise HTTPException(status_code=404, detail="Страница записи не найдена")
    return public_business_view(db, business)


@router.get(f"/public/businesses/{{slug}}/availability")
def availability(slug: str, service_id: UUID, day: date, db: Session = Depends(get_db)):
    business = db.query(Business).filter_by(slug=slug, active=True, published=True).first()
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


@router.post(f"/public/businesses/{{slug}}/recommendations", response_model=RecommendationView)
def recommend(slug: str, payload: RecommendationInput, db: Session = Depends(get_db)):
    business = db.query(Business).filter_by(slug=slug, active=True, published=True).first()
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


@router.get("/public/templates")
def list_templates():
    from app.templates import TEMPLATES
    return TEMPLATES
