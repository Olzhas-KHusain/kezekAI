import json
from datetime import datetime, timedelta
from uuid import UUID, uuid4

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_early_slot import make_booking, setup as early_setup
from test_owner import API
from test_reserve import payload, post
from test_slots import create_team

from app.config import settings
from app.db import SessionLocal
from app.integrations.email_worker import deliver_one
from app.main import app


def enable(monkeypatch):
    monkeypatch.setattr(settings, "resend_api_key", "re_test_123456")
    monkeypatch.setattr(settings, "resend_from", "KezekAI <noreply@kezekai.kz>")
    monkeypatch.setattr(settings, "resend_api_base", "https://api.resend.test")
    monkeypatch.setattr(settings, "email_reminder_minutes", 1)


def customer_account():
    account = TestClient(app)
    email = uuid4().hex + "@example.com"
    assert account.post(
        API + "/auth/register",
        json=dict(name="Данияр", email=email, password=uuid4().hex),
    ).is_success
    return account, email


def test_resend_config(monkeypatch):
    monkeypatch.setattr(settings, "resend_api_key", "")
    assert not settings.resend_enabled
    monkeypatch.setattr(settings, "resend_api_key", "re_test_123456")
    monkeypatch.setattr(settings, "resend_from", "no-at-sign")
    assert not settings.resend_enabled
    monkeypatch.setattr(settings, "resend_from", "KezekAI <noreply@kezekai.kz>")
    assert settings.resend_enabled


def test_booking_emails_are_queued_and_delivered(monkeypatch):
    enable(monkeypatch)
    admin, slug, service, team = create_team("barbershop")
    customer, email = customer_account()
    booking = post(customer, payload(customer, slug, service, travel=False)).json()
    admin_email = admin.get(API + "/auth/me").json()["email"]
    path = "/admin/bookings/" + booking["id"]

    with SessionLocal.begin() as db:
        rows = db.execute(
            text("SELECT kind, status FROM email_deliveries ORDER BY kind")
        ).all()
    assert ("requested", "pending") in [tuple(row) for row in rows]
    assert post(
        admin, {"employee_user_id": team[0][0]}, path=path + "/confirm"
    ).is_success
    with SessionLocal.begin() as db:
        db.execute(
            text("UPDATE users SET telegram_language='en' WHERE email=:email"),
            {"email": email},
        )
        kinds = {
            (row[0], row[1])
            for row in db.execute(
                text("""
                    SELECT d.kind, u.email FROM email_deliveries d
                    JOIN users u ON u.id=d.user_id
                """)
            ).all()
        }
    assert ("requested", admin_email) in kinds
    assert ("confirmed", email) in kinds
    assert ("reminder", email) in kinds

    sent = []

    def receive(request):
        sent.append(request)
        return httpx.Response(200, json={"id": "email_123"})

    with httpx.Client(transport=httpx.MockTransport(receive)) as client:
        while deliver_one(client):
            pass
    to_customer = [
        request
        for request in sent
        if json.loads(request.content)["to"] == [email]
        and "Booking confirmed" in json.loads(request.content)["subject"]
    ]
    assert len(to_customer) == 1
    request = to_customer[0]
    assert str(request.url) == "https://api.resend.test/emails"
    assert request.headers["Authorization"] == "Bearer re_test_123456"
    body = json.loads(request.content)
    assert body["from"] == "KezekAI <noreply@kezekai.kz>"
    assert body["subject"] == "Booking confirmed — Arman"
    assert "Arman" in body["text"] and "Стрижка" in body["text"]
    assert "Date and time (Almaty)" in body["text"]
    with SessionLocal.begin() as db:
        accepted = db.scalar(
            text(
                "SELECT count(*) FROM email_deliveries "
                "WHERE status='accepted' AND provider_id='email_123'"
            )
        )
    assert accepted == len(sent)


def test_email_early_offer_uses_new_time(monkeypatch):
    enable(monkeypatch)
    admin, slug, service, _, first, later = early_setup()
    early_customer, _ = customer_account()
    waiting, email = customer_account()
    early = make_booking(early_customer, slug, service, first)
    target = make_booking(waiting, slug, service, later)
    assert waiting.put(f"/api/v1/bookings/{target['id']}/early-slot").is_success
    assert post(
        early_customer, None, uuid4().hex, "/bookings/" + early["id"] + "/cancel"
    ).is_success
    sent = []

    def receive(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "email_early"})

    with httpx.Client(transport=httpx.MockTransport(receive)) as client:
        while deliver_one(client):
            pass
    offer_mail = [
        item for item in sent if "Освободилось время раньше" in item["subject"]
    ]
    assert len(offer_mail) == 1
    assert offer_mail[0]["to"] == [email]
    expected = datetime.fromisoformat(first).strftime("%d.%m.%Y %H:%M")
    assert expected in offer_mail[0]["text"]


def test_email_reminder_moves_with_early_slot(monkeypatch):
    enable(monkeypatch)
    admin, slug, service, team, first, later = early_setup()
    early_customer, _ = customer_account()
    waiting, email = customer_account()
    early = make_booking(early_customer, slug, service, first)
    target = make_booking(waiting, slug, service, later)
    for booking in (early, target):
        assert post(
            admin,
            {"employee_user_id": team[0][0]},
            path="/admin/bookings/" + booking["id"] + "/confirm",
        ).is_success
    booking_id = UUID(target["id"])

    def reminder_due_at():
        with SessionLocal.begin() as db:
            return db.scalar(
                text("""
                    SELECT d.due_at FROM email_deliveries d
                    JOIN booking_notice_events e ON e.id=d.event_id
                    JOIN users u ON u.id=d.user_id
                    WHERE d.kind='reminder' AND e.booking_id=:bid
                      AND u.email=:email
                """),
                {"bid": booking_id, "email": email},
            )

    assert reminder_due_at() == datetime.fromisoformat(later) - timedelta(
        minutes=settings.email_reminder_minutes
    )
    assert waiting.put(f"/api/v1/bookings/{target['id']}/early-slot").is_success
    assert post(
        early_customer, None, uuid4().hex, "/bookings/" + early["id"] + "/cancel"
    ).is_success
    offers = waiting.get("/api/v1/early-slot").json()["offers"]
    assert len(offers) == 1
    assert waiting.post(f"/api/v1/early-slot/offers/{offers[0]['id']}/accept").is_success
    assert reminder_due_at() == datetime.fromisoformat(first) - timedelta(
        minutes=settings.email_reminder_minutes
    )


def test_email_retry_and_failure(monkeypatch):
    enable(monkeypatch)
    with SessionLocal.begin() as db:
        db.execute(text("DELETE FROM email_deliveries"))
    admin, slug, service, _ = create_team("barbershop")
    admin_email = admin.get(API + "/auth/me").json()["email"]
    customer, _ = customer_account()
    post(customer, payload(customer, slug, service, travel=False))
    with SessionLocal.begin() as db:
        db.execute(text("UPDATE email_deliveries SET due_at=now()"))
    responses = [
        httpx.Response(
            429, headers={"Retry-After": "7"}, json={"message": "rate limited"}
        ),
        httpx.Response(403, json={"message": "domain not verified"}),
    ]
    with httpx.Client(
        transport=httpx.MockTransport(lambda request: responses.pop(0))
    ) as client:
        assert deliver_one(client)
        with SessionLocal.begin() as db:
            row = (
                db.execute(
                    text("""
                        SELECT d.status, d.attempts, d.due_at > now() + interval '5 seconds' AS delayed
                        FROM email_deliveries d JOIN users u ON u.id=d.user_id
                        WHERE u.email=:email AND d.kind='requested'
                    """),
                    {"email": admin_email},
                )
                .mappings()
                .one()
            )
        assert row["status"] == "pending"
        assert row["attempts"] == 1 and row["delayed"] is True
        with SessionLocal.begin() as db:
            db.execute(text("UPDATE email_deliveries SET due_at=now() WHERE status='pending'"))
        assert deliver_one(client)
    with SessionLocal.begin() as db:
        assert (
            db.scalar(
                text(
                    "SELECT status FROM email_deliveries "
                    "WHERE kind='requested' AND user_id=(SELECT id FROM users WHERE email=:email)"
                ),
                {"email": admin_email},
            )
            == "failed"
        )
