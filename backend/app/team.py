from fastapi import HTTPException
from sqlalchemy import func, select

from app.models import BusinessHours, EmployeeHours, EmployeeService, Membership, Service, User


def set_services(db, business_id, employee_id, ids):
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "Повтор услуги")
    if (
        not db.query(Membership)
        .filter_by(business_id=business_id, user_id=employee_id, role="employee")
        .first()
    ):
        raise HTTPException(404, "Сотрудник не найден")
    count = (
        db.query(Service)
        .filter_by(business_id=business_id, active=True)
        .filter(Service.id.in_(ids))
        .count()
    )
    if count != len(ids):
        raise HTTPException(404, "Услуга не найдена")
    db.query(EmployeeService).filter_by(
        business_id=business_id, employee_user_id=employee_id
    ).delete()
    db.add_all(
        [
            EmployeeService(business_id=business_id, employee_user_id=employee_id, service_id=i)
            for i in ids
        ]
    )
    db.flush()


def member(db, business_id, user):
    ids = db.scalars(
        select(EmployeeService.service_id).filter_by(
            business_id=business_id, employee_user_id=user.id
        )
    ).all()
    return dict(id=user.id, name=user.name, email=user.email, role=user.role, service_ids=ids)


def qualified(db, business_id, service_id):
    return (
        db.query(User)
        .join(Membership, Membership.user_id == User.id)
        .join(EmployeeService, EmployeeService.employee_user_id == User.id)
        .filter(
            User.active,
            User.role == "employee",
            Membership.business_id == business_id,
            Membership.role == "employee",
            EmployeeService.business_id == business_id,
            EmployeeService.service_id == service_id,
        )
        .order_by(User.id)
        .all()
    )


def publish(db, business):
    for service in db.query(Service).filter_by(business_id=business.id, active=True):
        if service.price_kzt is None:
            raise HTTPException(409, "Укажите цену услуги")
        for employee in qualified(db, business.id, service.id):
            shifts = db.query(EmployeeHours).filter_by(
                business_id=business.id, employee_user_id=employee.id, active=True
            )
            for shift in shifts:
                hours = (
                    db.query(BusinessHours)
                    .filter_by(business_id=business.id, weekday=shift.weekday, active=True)
                    .first()
                )
                if hours:
                    start = max(hours.opens_at, shift.opens_at)
                    end = min(hours.closes_at, shift.closes_at)
                    if (
                        (end.hour - start.hour) * 60 + end.minute - start.minute
                        >= service.duration_minutes + service.buffer_minutes
                    ):
                        if not business.published:
                            business.first_published_at = func.clock_timestamp()
                        business.published = True
                        db.commit()
                        return
    raise HTTPException(409, "Добавьте услугу и назначьте сотрудника с подходящим графиком")
