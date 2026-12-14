from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.main import app
from app.seed_demo import main as seed

API = "/api/v1"


def test_lifecycle(client, monkeypatch):
    password = uuid4().hex
    for key, value in dict(
        ADMIN_EMAIL="owner@example.com",
        ADMIN_PASSWORD=password,
        EMPLOYEE_EMAIL="staff@example.com",
        EMPLOYEE_PASSWORD=password,
        BUSINESS_NAME="Kezek",
        BUSINESS_SLUG="baseline",
    ).items():
        monkeypatch.setenv("SEED_" + key, value)
    seed()

    def login(name):
        session = TestClient(app)
        assert session.post(
            API + "/auth/token", json={"email": name + "@example.com", "password": password}
        ).is_success
        return session

    admin, staff = login("owner"), login("staff")
    assert (
        client.post(
            API + "/auth/register",
            json={"name": "Аружан", "email": "client@example.com", "password": password},
        ).status_code
        == 201
    )
    base = API + "/public/businesses/baseline"
    service = client.get(base).json()["services"][0]["id"]
    day = datetime.now(ZoneInfo("Asia/Almaty")).date() + timedelta(days=1)
    if day.weekday() == 6:
        day += timedelta(days=1)
    quote = client.get(
        base + "/availability", params={"day": str(day), "service_id": service}
    ).json()
    slot = quote["slots"][0]

    def key():
        return {"Idempotency-Key": uuid4().hex}

    result = client.post(
        API + "/bookings",
        json={
            "business_slug": "baseline",
            "service_id": service,
            "addon_ids": [],
            "quote_version": quote["quote_version"],
            **slot,
        },
        headers=key(),
    )
    assert result.status_code == 201, result.text
    booking = result.json()
    assert booking["status"] == "requested"
    confirm = API + "/admin/bookings/" + booking["id"] + "/confirm"
    assert (
        admin.post(
            confirm,
            json={
                "employee_user_id": admin.get(API + "/admin/bookings").json()[0]["employee_user_id"]
            },
            headers=key(),
        ).json()["status"]
        == "confirmed"
    )
    jobs = staff.get(API + "/employee/jobs", params={"day": str(day)}).json()
    assert len(jobs) == 1 and jobs[0]["status"] == "assigned"
    for status in ("in_progress", "completed"):
        assert (
            staff.post(
                API + "/employee/jobs/" + jobs[0]["id"] + "/status",
                json={"status": status},
                headers=key(),
            ).json()["status"]
            == status
        )
    assert client.get(API + "/bookings/mine").json()[0]["status"] == "completed"
