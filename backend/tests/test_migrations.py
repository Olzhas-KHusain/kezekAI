from pathlib import Path
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from app.db import engine, initialize_database


def test_bootstrap_is_versioned_and_repeatable():
    initialize_database()
    assert "alembic_version" in inspect(engine).get_table_names()
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM alembic_version")) == 1
        assert (
            conn.scalar(
                text(
                    "SELECT count(*) FROM pg_constraint WHERE conrelid='bookings'::regclass AND conname='ex_booking_employee_time_overlap'"
                )
            )
            == 1
        )


def test_upgrade_keeps_existing_catalog_unpublished():
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    schema = "legacy_" + uuid4().hex
    with engine.connect() as connection:
        # The entire fixture, including its DDL, rolls back on close.
        connection.execute(text(f"CREATE SCHEMA {schema}"))
        connection.execute(text(f"SET LOCAL search_path TO {schema}, public"))
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "001_base")
        ids = {"business": uuid4(), "service": uuid4()}
        connection.execute(
            text("""
                INSERT INTO businesses (id, name, slug, timezone, opening_time, closing_time, active)
                VALUES (:business, 'Tulpar', 'tulpar', 'Asia/Almaty', '09:00', '19:00', true)
            """), ids
        )
        connection.execute(
            text("""
                INSERT INTO services (id, business_id, name, duration_minutes, buffer_minutes, active)
                VALUES (:service, :business, 'Мойка', 45, 15, true)
            """), ids
        )
        ids.update(staff=uuid4(), customer=uuid4(), booking=uuid4(), membership=uuid4())
        for role, key in [("employee", "staff"), ("customer", "customer")]:
            connection.execute(text("""
                INSERT INTO users (id, email, name, password_hash, role, active, created_at)
                VALUES (:id, :email, :name, 'fixture', :role, true, now())
            """), dict(id=ids[key], email=key+"@example.com", name=key, role=role))
        connection.execute(text("""
            INSERT INTO memberships (id, business_id, user_id, role)
            VALUES (:membership, :business, :staff, 'employee')
        """), ids)
        connection.execute(text("""
            INSERT INTO bookings (id, business_id, customer_user_id, service_id, employee_user_id,
                start_at, end_at, buffer_minutes, status, idempotency_key, created_at)
            VALUES (:booking,:business,:customer,:service,:staff,now(),now()+interval '45 minutes',
                15,'requested','legacy-fixture',now())
        """), ids)
        legacy_query = text("""
            SELECT id, business_id, service_id, customer_user_id, employee_user_id, start_at, end_at,
                   buffer_minutes, status, idempotency_key FROM bookings WHERE id=:booking
        """)
        original = connection.execute(legacy_query, ids).one()
        command.upgrade(cfg, "head")
        assert connection.execute(legacy_query, ids).one() == original
        row = connection.execute(
            text("""
                SELECT b.published, b.mode, s.name, s.duration_minutes, s.buffer_minutes, s.price_kzt
                FROM businesses b JOIN services s ON s.business_id = b.id
                WHERE b.id = :business AND s.id = :service
            """), ids
        ).one()
        assert tuple(row) == (False, None, "Мойка", 45, 15, None)
        assert connection.execute(text("""
            SELECT created_at, first_published_at, creator_id FROM businesses WHERE id=:business
        """), ids).one() == (None, None, None)
        assert connection.scalar(text("SELECT analytics_origin FROM users LIMIT 1")) == "UNKNOWN"
