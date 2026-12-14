from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from test_owner import API
from test_slots import create_team, quote

from app.main import app


def customer():
    c = TestClient(app)
    assert c.post(
        API + "/auth/register",
        json=dict(name="Данияр", email=uuid4().hex + "@example.com", password=uuid4().hex),
    ).is_success
    return c


def payload(c, slug, service, travel=True):
    q = quote(c, slug, service)
    body = dict(
        service_id=service["id"],
        business_slug=slug,
        addon_ids=q["addon_ids"],
        quote_version=q["quote_version"],
        starts_at=q["slots"][0]["starts_at"],
    )
    if travel:
        body["customer_address"] = "Алматы, тест 25"
    return body


def post(c, body, key=None, path="/bookings"):
    return c.post(API + path, json=body, headers={"Idempotency-Key": key or uuid4().hex})


def race(*functions):
    barrier = Barrier(len(functions))

    def run(f):
        barrier.wait(timeout=10)
        return f()

    with ThreadPoolExecutor(max_workers=len(functions)) as executor:
        return list(executor.map(run, functions))


@pytest.mark.parametrize("size", [1, 2])
def test_reservation(size):
    a, slug, s, team = create_team(size=size)
    c, d = customer(), customer()
    data = payload(c, slug, s)
    for invalid in [
        dict(customer_address="  "),
        dict(total_price_kzt=1),
        dict(employee_user_id=team[0][0]),
        dict(addon_ids=data["addon_ids"] * 2),
    ]:
        assert post(c, data | invalid).status_code == 422
    result = race(lambda: post(c, data), lambda: post(d, data))
    assert sorted(r.status_code for r in result) == ([201, 409] if size == 1 else [201, 201])
    rows = a.get(API + "/admin/bookings").json()
    assert len(set(row["employee_user_id"] for row in rows)) == size
    assert quote(c, slug, s)["slots"][0]["starts_at"][11:16] == "10:15"


def test_checkout_snapshot():
    a, slug, s, _ = create_team("barbershop")
    c = customer()
    data = payload(c, slug, s, False)
    key = uuid4().hex
    responses = race(lambda: post(c, data, key), lambda: post(c, data, key))
    assert all(r.status_code == 201 for r in responses)
    assert responses[0].json() == responses[1].json()
    assert responses[0].json()["start_at"] == data["starts_at"]
    assert responses[0].json()["end_at"].endswith("+05:00")
    assert post(c, data | {"addon_ids": []}, key).status_code == 409
    assert a.put(
        API + "/admin/services/" + s["id"],
        json=dict(name="Стрижка", price_kzt=6000, duration_minutes=45),
    ).is_success
    old = c.get(API + "/bookings/mine").json()
    assert len(old) == 1 and old[0]["total_price_kzt"] == 7500 and old[0]["duration_minutes"] == 60
    assert old[0]["service_address"] == "Тест, 1"
    assert post(c, data | {"addon_ids": []}).status_code == 409


def test_invalid_times_and_expired_addons():
    a, slug, service, _ = create_team()
    c = customer()
    data = payload(c, slug, service)
    day = data["starts_at"][:10]
    for time, status in [
        ("2020-01-01T10:00:00+05:00", 422),
        (day + "T09:00:00", 422),
        (day + "T07:45:00+05:00", 409),
        (day + "T18:00:00+05:00", 409),  # Buffer exceeds the 20:00 closing time.
    ]:
        assert post(c, data | {"starts_at": time}).status_code == status
    assert a.put(
        API + "/admin/services/" + service["id"],
        json=dict(name="Уборка", price_kzt=12500, duration_minutes=90),
    ).is_success
    assert post(c, data).status_code == 409
    assert post(c, data | {"addon_ids": [str(uuid4())]}).status_code == 404
    assert c.get(API + "/bookings/mine").json() == []
