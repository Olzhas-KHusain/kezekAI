from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

API = "/api/v1"
HOURS = [dict(weekday=i, opens_at="08:00", closes_at="20:00") for i in range(7)]


def owner(mode="at_business", password=None, **extra):
    slug = "a-" + uuid4().hex
    payload = dict(
        name="Дана",
        email=slug + "@example.com",
        password=password or uuid4().hex,
        business_name="Arman",
        slug=slug,
        mode=mode,
        address="Тест, 1" if mode == "at_business" else None,
        business_hours=HOURS,
        **extra,
    )
    admin = TestClient(app)
    response = admin.post(API + "/auth/register-owner", json=payload)
    assert response.status_code == 201, response.text
    assert response.json()["user"]["role"] == "admin"
    return admin, payload


def test_owner(client):
    admin, data = owner()
    assert admin.get(API + "/admin/business").json()["booking_path"] == "/book/" + data["slug"]
    assert client.get(API + "/public/businesses/" + data["slug"]).status_code == 404
    assert client.post(API + "/auth/register-owner", json=data).status_code == 409
    assert (
        client.post(
            API + "/auth/register",
            json=dict(name="Дана", email=data["email"], password=data["password"], role="admin"),
        ).status_code
        == 422
    )
    assert client.get(API + "/admin/business").status_code == 401
