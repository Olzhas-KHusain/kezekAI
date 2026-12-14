import json
from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.db import get_db
from app.api.deps import get_admin_business
from app.integrations import geocoder
from app.models import User
from app.security import current_user

router = APIRouter()
CITIES = json.loads((Path(__file__).parent / "data/cities.json").read_text(encoding="utf8"))
CITY_IDS = {c["id"] for c in CITIES}
CATEGORIES = dict(
    zip(
        [
            "beauty",
            "health",
            "home",
            "auto",
            "education",
            "repair",
            "photo",
            "events",
            "pets",
            "other",
        ],
        [
            "Красота и уход",
            "Здоровье",
            "Дом и уборка",
            "Авто",
            "Обучение",
            "Ремонт",
            "Фото и видео",
            "Мероприятия",
            "Животные",
            "Прочее",
        ],
    )
)


@router.get("/public/directory")
def directory():
    return {"cities": CITIES, "categories": [{"id": k, "name": v} for k, v in CATEGORIES.items()]}


@router.get("/public/geocode")
def geocode(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
):
    """Resolve browser coordinates to a directory city through 2GIS.

    Coordinates are used for this single request and are not stored or logged.
    """
    if not geocoder.configured():
        return {"configured": False, "city_id": None}
    try:
        name = geocoder.reverse_city(lat, lon)
    except geocoder.GeocoderError:
        return {"configured": True, "city_id": None}
    city_id = geocoder.match_city(name, CITIES, lat, lon) if name else None
    return {"configured": True, "city_id": city_id}


class DiscoveryInput(BaseModel):
    city_id: int
    categories: dict[UUID, str] = Field(default_factory=dict)


@router.get("/admin/discovery")
def admin_directory(user: User = Depends(current_user), db: Session = Depends(get_db)):
    b = get_admin_business(db, user)
    city = db.scalar(text("SELECT city_id FROM businesses WHERE id=:id"), {"id": b.id})
    rows = db.execute(text("SELECT id,category FROM services WHERE business_id=:id"), {"id": b.id})
    return {"city_id": city, "categories": {str(r.id): r.category for r in rows}}


@router.put("/admin/discovery")
def update_directory(
    data: DiscoveryInput, user: User = Depends(current_user), db: Session = Depends(get_db)
):
    b = get_admin_business(db, user)
    if data.city_id not in CITY_IDS or any(c not in CATEGORIES for c in data.categories.values()):
        raise HTTPException(422, "Выберите город и категории из справочника")
    own = set(db.scalars(text("SELECT id FROM services WHERE business_id=:id"), {"id": b.id}))
    if not set(data.categories).issubset(own):
        raise HTTPException(404, "Услуга не найдена")
    db.execute(
        text("UPDATE businesses SET city_id=:city WHERE id=:id"), {"city": data.city_id, "id": b.id}
    )
    for sid, cat in data.categories.items():
        db.execute(
            text("UPDATE services SET category=:cat WHERE id=:id AND business_id=:bid"),
            {"id": sid, "bid": b.id, "cat": cat},
        )
    db.commit()
    return {"status": "updated"}


@router.get("/public/catalog")
def catalog(
    q: str = Query("", max_length=160),
    city_id: int | None = None,
    category: str | None = None,
    page: int = Query(1, ge=1, le=10000),
    db: Session = Depends(get_db),
):
    if city_id is not None and city_id not in CITY_IDS:
        raise HTTPException(422, "Город не найден")
    if category is not None and category not in CATEGORIES:
        raise HTTPException(422, "Категория не найдена")
    clauses = ["b.active", "b.published", "s.active", "s.price_kzt IS NOT NULL"]
    params = {}
    if city_id is not None:
        clauses.append("b.city_id=:city")
        params["city"] = city_id
    if category:
        clauses.append("s.category=:category")
        params["category"] = category
    if q.strip():
        clauses.append("(strpos(lower(s.name),lower(:q))>0 OR strpos(lower(b.name),lower(:q))>0)")
        params["q"] = q.strip()
    where = " AND ".join(clauses)
    total = db.scalar(
        text(
            "SELECT count(*) FROM services s JOIN businesses b ON b.id=s.business_id WHERE " + where
        ),
        params,
    )
    rows = (
        db.execute(
            text(
                "SELECT s.id,s.name,s.price_kzt,s.duration_minutes,s.category,b.name business_name,b.slug,b.city_id,b.mode FROM services s JOIN businesses b ON b.id=s.business_id WHERE "
                + where
                + " ORDER BY lower(s.name),s.id LIMIT 24 OFFSET :offset"
            ),
            params | {"offset": (page - 1) * 24},
        )
        .mappings()
        .all()
    )
    return {"items": [dict(r) for r in rows], "total": total, "page": page, "page_size": 24}
