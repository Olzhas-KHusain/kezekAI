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
