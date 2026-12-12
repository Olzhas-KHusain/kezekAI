from fastapi import HTTPException
from app.models import Addon, Service


def save_service(db, business_id, data, service_id=None):
    if service_id:
        service = db.query(Service).filter_by(id=service_id, business_id=business_id, active=True).one_or_none()
        if not service:
            raise HTTPException(404, "Услуга не найдена")
        db.query(Addon).filter_by(service_id=service.id, business_id=business_id).update({"active": False})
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
