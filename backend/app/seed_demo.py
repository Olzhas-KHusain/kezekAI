"""Create synthetic local demo data using credentials provided by the developer."""

import os
from datetime import time

from app.config import settings
from app.db import SessionLocal, initialize_database
from app.models import Business, BusinessHours, EmployeeHours, Membership, Service, User
from app.security import hash_password


def required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit(f"Set {name} before running the local demo seed.")
    return value


def main():
    if settings.app_env != "test":
        raise SystemExit("Demo seed is disabled outside an isolated test environment")
    initialize_database()
    admin_email = required("SEED_ADMIN_EMAIL").lower()
    admin_password = required("SEED_ADMIN_PASSWORD")
    employee_email = required("SEED_EMPLOYEE_EMAIL").lower()
    employee_password = required("SEED_EMPLOYEE_PASSWORD")
    if min(len(admin_password), len(employee_password)) < 12:
        raise SystemExit("Local demo passwords must be at least 12 characters.")
    business_name = required("SEED_BUSINESS_NAME")
    business_slug = required("SEED_BUSINESS_SLUG").lower()

    with SessionLocal() as db:
        if db.query(Business).filter_by(slug=business_slug).first():
            raise SystemExit(
                "That demo business slug already exists; use a fresh local database or another slug."
            )
        admin = User(
            email=admin_email,
            name="Аружан",
            password_hash=hash_password(admin_password),
            role="admin",
        )
        employee = User(
            email=employee_email,
            name="Асқар",
            password_hash=hash_password(employee_password),
            role="employee",
        )
        business = Business(
            published=True,
            mode="at_business",
            address="Алматы, демо-адрес 1",
            name=business_name,
            slug=business_slug,
            timezone="Asia/Almaty",
        )
        db.add_all([admin, employee, business])
        db.flush()
        db.add_all(
            [
                Membership(business_id=business.id, user_id=admin.id, role="admin"),
                Membership(business_id=business.id, user_id=employee.id, role="employee"),
                Service(
                    business_id=business.id,
                    name="Первичная консультация",
                    price_kzt=5000,
                    description="Универсальная демонстрационная услуга. Измените в кабинете бизнеса.",
                    duration_minutes=45,
                    buffer_minutes=0,
                ),
            ]
        )
        from app.team import set_services

        db.flush()
        set_services(
            db,
            business.id,
            employee.id,
            [db.query(Service).filter_by(business_id=business.id).one().id],
        )
        for weekday in range(7):
            db.add(
                BusinessHours(
                    business_id=business.id,
                    weekday=weekday,
                    opens_at=time(9, 0),
                    closes_at=time(18, 0),
                )
            )
            db.add(
                EmployeeHours(
                    business_id=business.id,
                    employee_user_id=employee.id,
                    weekday=weekday,
                    opens_at=time(9, 0),
                    closes_at=time(18, 0),
                )
            )
        db.commit()
        print(f"Created local synthetic business: /book/{business.slug}")
        print(f"Admin: {admin_email}; employee: {employee_email}; customer: register in the UI.")


if __name__ == "__main__":
    main()
