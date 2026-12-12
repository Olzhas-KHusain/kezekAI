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
        command.upgrade(cfg, "head")
        row = connection.execute(
            text("""
                SELECT b.published, b.mode, s.name, s.duration_minutes, s.buffer_minutes, s.price_kzt
                FROM businesses b JOIN services s ON s.business_id = b.id
                WHERE b.id = :business AND s.id = :service
            """), ids
        ).one()
        assert tuple(row) == (False, None, "Мойка", 45, 15, None)
