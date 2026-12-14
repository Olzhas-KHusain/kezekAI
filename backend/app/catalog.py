from fastapi import HTTPException

from app.models import Addon, Service


def save_service(db, business_id, data, service_id=None):
    if service_id:
        service = (
            db.query(Service)
            .filter_by(id=service_id, business_id=business_id, active=True)
            .one_or_none()
        )
        if not service:
            raise HTTPException(404, "Услуга не найдена")
        db.query(Addon).filter_by(service_id=service.id, business_id=business_id).update(
            {"active": False}
        )
    else:
        service = Service(business_id=business_id)
        db.add(service)
    for key, value in data.model_dump(exclude={"addons"}).items():
        setattr(service, key, value)
    db.flush()
    for item in data.addons:
        db.add(Addon(business_id=business_id, service_id=service.id, **item.model_dump()))
    db.flush()
    db.expire(service, ["addons"])
    return service


def find_business(db, slug, lock=False):
    from app.models import Business

    query = db.query(Business).filter_by(slug=slug, active=True, published=True)
    business = (query.with_for_update() if lock else query).first()
    if not business:
        raise HTTPException(404, "Страница записи не найдена")
    return business


def quote(db, business, service_id, addon_ids, *, checkout=False):
    import hashlib
    import json
    from types import SimpleNamespace

    service = (
        db.query(Service)
        .filter_by(id=service_id, business_id=business.id, active=True)
        .one_or_none()
    )
    if not service or service.price_kzt is None:
        raise HTTPException(404, "Услуга недоступна")
    if len(set(addon_ids)) != len(addon_ids):
        raise HTTPException(422, "Дополнение можно выбрать один раз")
    addons = [
        dict(addon_id=a.id, name=a.name, price_kzt=a.price_kzt, duration_minutes=a.duration_minutes)
        for a in service.addons
        if a.business_id == business.id and a.id in addon_ids
    ]
    if len(addons) != len(addon_ids):
        if checkout:
            # A previously quoted add-on can be retired by a catalog edit.
            known = (
                db.query(Addon)
                .filter_by(business_id=business.id, service_id=service.id)
                .filter(Addon.id.in_(addon_ids))
                .count()
            )
            if known == len(addon_ids):
                raise HTTPException(409, "Дополнения изменились. Выберите услугу заново")
        raise HTTPException(404, "Дополнение недоступно")
    result = dict(
        service_name=service.name,
        addons=addons,
        base_price_kzt=service.price_kzt,
        base_duration_minutes=service.duration_minutes,
        total_price_kzt=service.price_kzt + sum(a["price_kzt"] for a in addons),
        duration_minutes=service.duration_minutes + sum(a["duration_minutes"] for a in addons),
        buffer_minutes=service.buffer_minutes,
    )
    material = json.dumps(
        [business.mode, business.address, service.id, result], default=str, sort_keys=True
    )
    return SimpleNamespace(**result, quote_version=hashlib.sha256(material.encode()).hexdigest())
