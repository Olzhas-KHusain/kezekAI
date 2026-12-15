"""Read-only inventory before migrating an existing deployment. Never prints personal data."""
import json

from sqlalchemy import inspect, text

from app.db import engine


def main():
    with engine.connect() as connection:
        connection.execute(text("SET TRANSACTION READ ONLY"))
        tables = set(inspect(connection).get_table_names())
        revision = connection.scalar(text("SELECT version_num FROM alembic_version")) if "alembic_version" in tables else None
        report = {"alembic_revision": revision, "table_count": len(tables), "demo_candidate_business_ids": []}
        if {"businesses", "memberships", "users"} <= tables:
            rows = connection.execute(text("""
                SELECT DISTINCT b.id FROM businesses b
                JOIN memberships m ON m.business_id=b.id
                JOIN users u ON u.id=m.user_id
                WHERE b.slug IN ('demo','baseline','seed-check')
                  AND u.email IN ('admin@example.com','owner@example.com','staff@example.com','customer@example.com')
            """))
            report["demo_candidate_business_ids"] = [str(row[0]) for row in rows]
        print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
