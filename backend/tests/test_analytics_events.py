"""TEST/SYNTHETIC. Exercise the HTTP boundary and the read-only report."""
from uuid import uuid4

from sqlalchemy import text
from test_reserve import API, create_team, customer, payload, post

from app.db import SessionLocal

PATH = API + "/analytics/events"


def view(slug=None):
    data = dict(event="page_view", journey=str(uuid4()), page="home")
    if slug:
        data.update(page="booking", slug=slug)
    return data


def test_validation_and_daily(client):
    event = view()
    for field in ("user_id", "business_id", "origin", "email", "timestamp", "url"):
        assert client.post(PATH, json=event | {field: "forged"}).status_code == 422
    assert client.post(PATH, json=view("not-a-real-tenant")).status_code == 404
    active = dict(event="user_active", journey=str(uuid4()))
    assert client.post(PATH, json=active).status_code == 401
    account = customer()
    for _ in range(2):
        assert account.post(PATH, json=active).status_code == 200
        assert client.post(PATH, json=event).status_code == 200
    with SessionLocal() as db:
        for table, body in (("product_visits", event), ("product_daily", active)):
            assert db.scalar(text(f"SELECT count(*) FROM {table} WHERE journey=:journey"), body) == 1


def test_tenant_and_visitor_binding(client):
    admin, slug, service, _ = create_team()
    event = view(slug)
    start = dict(event="booking_started", journey=event["journey"])
    assert client.post(PATH, json=event).is_success
    assert admin.post(PATH, json=start).status_code == 409
    assert client.post(PATH, json=start).is_success
    assert client.post(PATH, json=start).is_success
    outsider = customer()
    body = payload(outsider, slug, service)
    assert outsider.post(API + "/bookings", json=body, headers={
        "Idempotency-Key": uuid4().hex, "X-Journey": event["journey"]}).status_code == 201
    with SessionLocal() as db:
        assert db.scalar(text("SELECT booking_id IS NULL FROM product_visits WHERE journey=:journey"),
                         event)


def test_rate_limit(client, monkeypatch):
    from app import analytics
    with SessionLocal.begin() as db:
        db.execute(text("TRUNCATE pricing_limits"))
    monkeypatch.setattr(analytics, "LIMIT", 1)
    assert client.post(PATH, json=view()).status_code == 200
    assert client.post(PATH, json=view()).status_code == 429


def test_registration_and_booking_links(client):
    _, slug, service, _ = create_team()
    event = view(slug)
    headers = {"X-Journey": event["journey"]}
    assert client.post(PATH, json=event).is_success
    assert client.post(PATH, json=dict(event="booking_started", journey=event["journey"])).is_success
    user = client.post(API + "/auth/register", headers=headers, json=dict(
        name="TEST", email=uuid4().hex + "@example.com", password=uuid4().hex))
    assert user.status_code == 201
    headers["Idempotency-Key"] = uuid4().hex
    data = payload(client, slug, service)
    for _ in range(2):
        booking = client.post(API + "/bookings", headers=headers, json=data)
        assert booking.status_code == 201
    with SessionLocal() as db:
        row = db.execute(text("""
            SELECT v.registered_id, v.viewer_id, v.booking_id, v.synthetic,
                   s.created_at<=s.first_published_at AS ordered
            FROM product_visits v JOIN businesses s ON s.id=v.business_id WHERE v.journey=:journey
        """), event).one()
        assert row.registered_id == row.viewer_id
        assert str(row.viewer_id) == user.json()["user"]["id"]
        assert str(row.booking_id) == booking.json()["id"]
        assert row.synthetic and row.ordered


def test_tracking_failure_does_not_rollback(client, monkeypatch):
    from app import analytics
    from sqlalchemy.exc import SQLAlchemyError

    _, slug, service, _ = create_team()

    def unavailable():
        raise SQLAlchemyError("synthetic failure")

    monkeypatch.setattr(analytics, "SessionLocal", unavailable)
    event = view(slug)
    assert client.post(PATH, json=event).is_success
    headers = {"X-Journey": event["journey"], "Idempotency-Key": uuid4().hex}
    assert client.post(API + "/auth/register", headers=headers, json=dict(
        name="TEST", email=uuid4().hex + "@example.com", password=uuid4().hex)).status_code == 201
    assert client.post(API + "/bookings", headers=headers,
                       json=payload(client, slug, service)).status_code == 201


def test_capacity_guard_and_forged_cookie(client, monkeypatch):
    from app import analytics

    event = view()
    client.cookies.set("product_visitor", str(uuid4()) + ".fake", domain="testserver.local")
    assert client.post(PATH, json=event).status_code == 200
    assert not client.cookies.get("product_visitor").endswith(".fake")
    monkeypatch.setattr(analytics, "MAX_BYTES", 1)
    assert client.post(PATH, json=view()).status_code == 429


def test_same_browser_cannot_cross_tenants(client):
    _, slug, _, _ = create_team()
    _, other, service, _ = create_team()
    event = view(slug)
    assert client.post(PATH, json=event).is_success
    assert client.post(PATH, json=dict(event="booking_started", journey=event["journey"])).is_success
    assert client.post(API + "/auth/register", json=dict(
        name="TEST", email=uuid4().hex + "@example.com", password=uuid4().hex)).is_success
    assert client.post(API + "/bookings", json=payload(client, other, service), headers={
        "X-Journey": event["journey"], "Idempotency-Key": uuid4().hex}).status_code == 201
    with SessionLocal() as db:
        assert db.scalar(text("SELECT booking_id IS NULL FROM product_visits WHERE journey=:journey"),
                         event)
