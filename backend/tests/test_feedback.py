from pathlib import Path
from uuid import UUID

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from test_team import create_team

from app.db import SessionLocal
from test_chat import account
from test_owner import API, owner

URL = API + "/feedback"
BODY = {"category": "bug", "description": "Синтетическая проверка формы"}


def test_submit_private_feedback():
    author, _ = account("Автор")
    result = author.post(URL, json=BODY)
    assert result.status_code == 201
    assert set(result.json()) == {"id"}
    assert UUID(result.json()["id"]).version == 4


def test_intake_boundaries(client):
    assert client.post(URL, json=BODY).status_code == 401
    author, _ = account("Автор")
    assert author.post(URL, json=BODY, headers={"Origin": "https://invalid.example"}).status_code == 403
    for bad in ({"category": "unknown"}, {"description": " padded "}, {"description": "     "}, {"description": "x"*1501},
                {"description": "hello\0"}, {"author_id": "fake"}, {"business_id": "fake"},
                {"status": "verified"}, {"segment": "admin"}):
        reply = author.post(URL, json=BODY | bad)
        assert reply.status_code == 422
        assert BODY["description"] not in reply.text
    for category in ("feature", "usability", "booking", "pricing", "general"):
        assert author.post(URL, json=BODY | {"category": category}).status_code == 201
    assert author.post(URL, json=BODY).status_code == 429


def test_no_business_access():
    admin, _, _, team = create_team()
    other, _ = owner()
    customer, _ = account("Клиент")
    for actor in (admin, team[0][1], customer, other):
        assert actor.post(URL, json=BODY).status_code == 201
        for method in ("GET", "PUT", "PATCH", "DELETE"):
            assert actor.request(method, URL).status_code == 405


def test_private_workflow():
    REPORT = (Path(__file__).parents[1] / "app/feedback_report.sql").read_text()
    author, _ = account("Автор")
    key = author.post(URL, json=BODY).json()["id"]
    with SessionLocal.begin() as db:
        def update(fields):
            db.execute(text(f"UPDATE product_feedback SET {fields} WHERE id=:id"), {"id": key})

        def report(origin="TEST/SYNTHETIC"):
            return db.execute(text(REPORT), {"start": start, "end": end, "origin": origin}).one()

        start, end = db.execute(text("""
            SELECT created_at, created_at + interval '1 microsecond'
            FROM product_feedback WHERE id=:id
        """), {"id": key}).one()
        assert report("UNKNOWN").volume == 0
        assert report().volume == 1
        assert report().response_hours is None
        with pytest.raises(IntegrityError), db.begin_nested():
            update("verified_at=clock_timestamp()")
        update("first_response_at=clock_timestamp()")
        update("triaged_at=clock_timestamp(), severity='high', priority='P1', owner='QA'")
        with db.begin_nested() as alternate:
            update("dismissed_at=clock_timestamp(), resolution='informational'")
            assert report().closed == 1
            assert report().verified is None
            assert report().conversion == 0
            alternate.rollback()
        update("issue_number=136")
        update("resolved_at=clock_timestamp(), resolution='synthetic test only'")
        update("verified_at=clock_timestamp(), evidence='synthetic test only'")
        update("closed_at=clock_timestamp()")
        assert db.scalar(text("SELECT status FROM product_feedback WHERE id=:id"), {"id": key}) == "closed"
        row = report()
        assert row.response_hours >= 0
        assert row.conversion == row.resolved == row.verified == row.closed == 1
        start = end
        assert report().volume == 0
        assert report().closed is None
        db.rollback()
