from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import text

from app.db import SessionLocal


@pytest.fixture(autouse=True)
def isolate_limits(monkeypatch):
    monkeypatch.delenv("PRICING_SMTP_HOST", raising=False)
    with SessionLocal() as db:
        db.execute(text("TRUNCATE pricing_limits"))
        db.commit()


base = "/api/v1/public/pricing/"
visitor = lambda: {"visitor": str(uuid4()), "test": False}
choice = dict(plan="Business", intent="demo")
details = dict(city="almaty", business="cleaning", team=3, role="owner",
               email="pricing@example.com", consent=True)


def test_funnel(client, monkeypatch):
    from app import pricing

    start = datetime.now(timezone.utc) - timedelta(hours=1)
    monkeypatch.setattr(pricing, "window", lambda: start)
    browser = visitor()
    for _ in range(2):
        assert client.post(base+"view", json=browser).status_code == 200
    assert client.post(base+"click", json=browser | choice).status_code == 200
    body = browser | choice | details
    response = client.post(base+"leads", json=body)
    assert response.json() == {"status": "unavailable"}
    assert client.post(base+"leads", json=body).json() == response.json()
    with SessionLocal() as db:
        result = pricing.report(db, start)
        assert result["visitors"] == result["clicks"] == result["submitted"] == 1
        assert result["qualified"] == 0
        assert details["email"] not in str(result)


def test_qualification(client, monkeypatch):
    from app import pricing

    start = datetime.now(timezone.utc) - timedelta(hours=2)
    monkeypatch.setattr(pricing, "window", lambda: start)
    for key in ("HOST", "USER", "PASSWORD", "FROM"):
        monkeypatch.setenv("PRICING_SMTP_"+key, "fixture")
    tokens = []
    monkeypatch.setattr(pricing, "deliver", lambda email, token: tokens.append(token))
    for i, changes in enumerate([{}, {}, {"city":"other"}, {"team":1}]):
        browser = visitor()
        click = browser | choice
        lead = click | details | changes
        if i >= 2:
            lead["email"] = f"other{i}@example.com"
        assert client.post(base+"leads", json=lead).status_code == 422
        client.post(base+"view", json=browser)
        client.post(base+"click", json=click)
        assert client.post(base+"leads", json=lead).json() == {"status":"accepted"}
        token = {"token":tokens.pop()}
        assert client.post(base+"confirm", json=token).status_code == 200
        assert client.post(base+"confirm", json=token).status_code == 422
    with SessionLocal() as db:
        data = pricing.report(db, start)
        assert data["qualified_by_plan"] == {"Starter":0, "Business":1, "Pro":0}
        assert data["conversion_pct"] == 25
        assert not data["thresholds_met"]


def test_exclusions_and_validation(client, monkeypatch):
    from app import pricing

    start = datetime.now(timezone.utc) - timedelta(hours=3)
    monkeypatch.setattr(pricing, "window", lambda: start)
    for agent, test in [("Googlebot",False), ("browser",True)]:
        headers = {"User-Agent":agent}
        browser = visitor() | {"test":test}
        for path, fields in [("view",{}), ("click",choice), ("leads",choice | details)]:
            response = client.post(base+path, json=browser | fields, headers=headers)
            assert response.status_code == 200
        assert response.json() == {"status":"inactive"}
    with SessionLocal() as db:
        result = pricing.report(db,start)
        assert result["conversion_pct"] is None
        assert result["visitors"] == result["submitted"] == result["clicks"] == 0
    browser = visitor()
    client.post(base+"view", json=browser)
    client.post(base+"click", json=browser | choice)
    for change in [{"consent":False},{"team":0},{"email":"invalid"},{"confirmed_at":True}]:
        response = client.post(base+"leads",json=browser | choice | details | change)
        assert response.status_code == 422
        assert details["email"] not in response.text


def test_limits(client, monkeypatch):
    from app import pricing

    monkeypatch.setattr(pricing, "window", lambda: None)
    for _ in range(16):
        response = client.post(base+"leads", json=visitor() | choice | details)
    assert response.status_code == 429


def test_plan_views_and_window(client, monkeypatch):
    from app import pricing

    start = datetime.now(timezone.utc) - timedelta(days=13)
    monkeypatch.setattr(pricing, "window", lambda: start)
    browser = visitor()
    for plan in ["Starter", "Starter", "Pro"]:
        assert client.post(base+"view", json=browser | {"plan":plan}).status_code == 200
    with SessionLocal() as db:
        result = pricing.report(db, start)
        assert result["visitors"] == 1
        assert result["views_by_plan"] == {"Starter":1, "Business":0, "Pro":1}
    start -= timedelta(days=1)
    assert client.post(base+"view",json=browser).json() == {"status":"inactive"}
    with SessionLocal() as db:
        assert pricing.report(db, start)["visitors"] == 0


def test_full_window_thresholds():
    from app import pricing

    start = datetime.now(timezone.utc) - timedelta(days=15)
    with SessionLocal() as db:
        # Synthetic rows in the test transaction only. The session rolls back on close.
        db.execute(text("""
            INSERT INTO pricing_events (campaign,visitor,action,created_at)
            SELECT :start,gen_random_uuid(),'view',:start FROM generate_series(1,100)
        """), {"start":start})
        db.execute(text("""
            INSERT INTO pricing_leads
            (campaign,visitor,plan,intent,city,business,team,role,email,consent,created_at,confirmed_at)
            SELECT campaign,visitor,'Business','demo','almaty','cleaning',3,'owner',
                   visitor::text || '@example.com',true,campaign,campaign + interval '1 hour'
            FROM pricing_events WHERE campaign=:start LIMIT 5
        """), {"start":start})
        assert pricing.report(db,start)["thresholds_met"]
        db.execute(text("""
            INSERT INTO pricing_events (campaign,visitor,action,created_at)
            VALUES (:start,gen_random_uuid(),'view',:start)
        """), {"start":start})
        assert not pricing.report(db,start)["thresholds_met"]


@pytest.mark.parametrize("intent", ["demo", "pilot"])
def test_smtp_preflight_retry_and_confirmation(client, monkeypatch, intent):
    from unittest.mock import MagicMock
    from app import pricing

    for key, value in dict(HOST="smtp.example.com", FROM="sender@example.com",
                           USER="local", PASSWORD="unused").items():
        monkeypatch.setenv("PRICING_SMTP_" + key, value)
    transport = MagicMock()
    monkeypatch.setattr(pricing.smtplib, "SMTP_SSL", transport)
    smtp = transport.return_value.__enter__.return_value
    monkeypatch.delenv("PRICING_START", raising=False)
    pricing.check_smtp()
    assert transport.call_args.args == ("smtp.example.com", 465)
    assert transport.call_args.kwargs["context"].check_hostname
    smtp.login.assert_called_once_with("local", "unused")
    smtp.send_message.assert_not_called()

    start = datetime.now(timezone.utc) - timedelta(minutes=1)
    monkeypatch.setattr(pricing, "window", lambda: start)
    browser = visitor()
    click = browser | choice | {"intent": intent}
    lead = click | details
    client.post(base + "view", json=browser)
    client.post(base + "click", json=click)
    smtp.send_message.side_effect = [TimeoutError(), None]
    assert client.post(base + "leads", json=lead).json()["status"] == "unavailable"
    assert client.post(base + "leads", json=lead).json()["status"] == "accepted"
    message = smtp.send_message.call_args.args[0]
    assert message["To"] == details["email"]
    url = message.get_content().strip().splitlines()[-1]
    prefix = pricing.settings.web_origin + "/pricing#confirm="
    assert url.startswith(prefix)
    assert client.post(base + "confirm", json={"token": url[len(prefix):]}).status_code == 200
    with SessionLocal() as db:
        report = pricing.report(db, start)
        assert report["submitted"] == report["qualified"] == 1
        assert details["email"] not in str(report)
