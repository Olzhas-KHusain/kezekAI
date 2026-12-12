from uuid import UUID, uuid4

import pytest
from test_confirm import setup
from test_owner import owner
from test_reserve import API, customer, post, race
from test_slots import quote, tomorrow

JOBS = API + "/employee/jobs?day=" + tomorrow()


def confirmed():
    a, c, team, b, path = setup()
    uid, staff = team[0]
    assert post(a, dict(employee_user_id=uid), path=path + "/confirm").is_success
    job = staff.get(JOBS).json()[0]
    row = a.get(API + "/admin/bookings").json()[0]
    for field in ("start_at", "end_at"):
        assert job[field] == row[field] == b[field]
        assert job[field].endswith("+05:00")
    return a, c, staff, b, path, "/employee/jobs/" + job["id"] + "/status"


@pytest.mark.parametrize("by_admin", [False, True])
def test_cancel_assigned(by_admin):
    a, c, staff, b, path, url = confirmed()
    key = uuid4().hex
    actor, route = (a, path) if by_admin else (c, path[6:])
    for _ in range(2):
        r = post(actor, None, key, route + "/cancel")
        assert r.is_success and r.json()["status"] == "cancelled"
    assert a.get(API + "/admin/bookings").json()[0]["job_status"] == "cancelled"
    assert post(staff, dict(status="in_progress"), path=url).status_code == 409
    slug = a.get(API + "/admin/business").json()["slug"]
    s = a.get(API + "/admin/services").json()[0]
    assert quote(c, slug, s)["slots"][0]["starts_at"][11:16] == "08:00"


def test_cancel_or_start():
    a, c, staff, b, path, url = confirmed()
    results = race(
        lambda: post(c, None, path=path[6:] + "/cancel"),
        lambda: post(staff, dict(status="in_progress"), path=url),
    )
    assert sorted(r.status_code for r in results) == [200, 409]
    row = a.get(API + "/admin/bookings").json()[0]
    assert (row["status"], row["job_status"]) in [
        ("cancelled", "cancelled"),
        ("confirmed", "in_progress"),
    ]


def test_permissions_and_transitions(client):
    a, c, staff, b, path, url = confirmed()
    other = customer()
    outsider, _ = owner()
    assert other.get(API + "/bookings/mine").json() == []
    assert post(other, None, path=path[6:] + "/cancel").status_code == 404
    assert post(outsider, None, path=path + "/cancel").status_code == 404
    assert outsider.get(API + "/admin/bookings").json() == []
    assert client.get(JOBS).status_code == 401
    assert c.get(JOBS).status_code == 403
    assert post(a, dict(status="completed"), path=url).status_code == 403
    assert post(staff, dict(status="completed"), path=url).status_code == 409
    assert post(staff, dict(status="cancelled"), path=url).status_code == 422
    for status in ("in_progress", "completed"):
        key = uuid4().hex
        for _ in range(2):
            assert post(staff, dict(status=status), key, url).json()["status"] == status
        assert post(c, None, path=path[6:] + "/cancel").status_code == 409
    assert post(staff, dict(status="in_progress"), path=url).status_code == 409
    assert post(a, None, path=path + "/cancel").status_code == 409
    assert c.get(API + "/bookings/mine").json()[0]["status"] == "completed"
    from app.db import SessionLocal
    from app.models import StatusEvent

    with SessionLocal() as session:
        events = session.query(StatusEvent).filter_by(entity_id=UUID(url.split("/")[-2])).all()
        assert sorted(e.to_status for e in events) == ["completed", "in_progress"]


def test_hide_cancel_after_start():
    a, c, staff, b, path, url = confirmed()
    assert c.get(API + "/bookings/mine").json()[0]["can_cancel"]
    assert post(staff, {"status": "in_progress"}, path=url).is_success
    assert not c.get(API + "/bookings/mine").json()[0]["can_cancel"]
