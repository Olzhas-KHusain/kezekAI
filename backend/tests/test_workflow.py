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


@pytest.mark.parametrize("current", ["assigned", "in_progress", "completed", "cancelled"])
def test_employee_transition_table(current):
    admin, client, staff, booking, path, url = confirmed()
    if current == "cancelled":
        assert post(client, None, path=path[6:] + "/cancel").is_success
    if current in ("in_progress", "completed"):
        assert post(staff, {"status": "in_progress"}, path=url).is_success
    if current == "completed":
        assert post(staff, {"status": "completed"}, path=url).is_success
    for target in ("assigned", "cancelled"):
        assert post(staff, {"status": target}, path=url).status_code == 422
    # Try rejected transitions and replays before the transition which changes state.
    outcomes = {
        "assigned": [("completed", 409), ("in_progress", 200)],
        "in_progress": [("in_progress", 200), ("completed", 200)],
        "completed": [("in_progress", 409), ("completed", 200)],
        "cancelled": [("in_progress", 409), ("completed", 409)],
    }
    for target, expected in outcomes[current]:
        assert post(staff, {"status": target}, path=url).status_code == expected


@pytest.mark.parametrize("state", ["requested", "confirmed", "completed", "cancelled"])
@pytest.mark.parametrize("command", ["confirm", "cancel"])
def test_admin_booking_transition_table(state, command):
    admin, customer_session, team, booking, path = setup()
    employee_id, staff = team[0]
    selection = {"employee_user_id": employee_id}
    if state in {"confirmed", "completed"}:
        assert post(admin, selection, path=path + "/confirm").is_success
    if state == "completed":
        job_id = staff.get(JOBS).json()[0]["id"]
        for status in ("in_progress", "completed"):
            assert post(
                staff, {"status": status}, path=f"/employee/jobs/{job_id}/status"
            ).is_success
    if state == "cancelled":
        assert post(admin, None, path=path + "/cancel").is_success

    result = post(admin, selection if command == "confirm" else None, path=path + "/" + command)
    allowed = state != "completed" and (command == "cancel" or state != "cancelled")
    assert result.status_code == (200 if allowed else 409)
    expected = ("confirmed" if command == "confirm" else "cancelled") if allowed else state
    assert customer_session.get(API + "/bookings/mine").json()[0]["status"] == expected


def test_cancel_notice_records_actor_only_once():
    from sqlalchemy import text

    from app.db import SessionLocal

    admin, client, staff, booking, path, url = confirmed()
    key = uuid4().hex
    for _ in range(2):
        assert post(client, None, key, path[6:] + "/cancel").is_success
    with SessionLocal() as db:
        rows = db.execute(
            text("""
            SELECT e.kind, u.role FROM booking_notice_events e JOIN users u ON u.id=e.actor_id
            WHERE booking_id=:id ORDER BY e.created_at
        """),
            {"id": UUID(booking["id"])},
        ).all()
    assert rows == [("requested", "customer"), ("confirmed", "admin"), ("cancelled", "customer")]
