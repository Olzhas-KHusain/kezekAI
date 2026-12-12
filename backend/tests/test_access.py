from uuid import UUID, uuid4

from sqlalchemy import select
from test_confirm import setup
from test_owner import HOURS, owner
from test_reserve import API, customer, payload, post
from test_slots import quote

from app.db import SessionLocal
from app.models import NotificationOutbox


def test_assignment_must_be_available_and_belong_to_the_business():
    a, c, team, booking, path = setup(2)
    slug = a.get(API + "/admin/business").json()["slug"]
    service = a.get(API + "/admin/services").json()[0]
    other, _ = owner()
    employee = {"employee_user_id": team[0][0]}
    assert other.get(API + path + "/candidates").status_code == 404
    assert post(other, employee, path=path + "/confirm").status_code == 404
    assert post(c, employee, path=path + "/confirm").status_code == 403
    assert post(a, {"employee_user_id": str(uuid4())}, path=path + "/confirm").status_code == 409
    assert post(a, employee, path=path + "/confirm").is_success
    with SessionLocal() as session:
        assert not session.scalar(
            select(NotificationOutbox).filter_by(booking_id=UUID(booking["id"]))
        )
    second = customer()
    data = payload(second, slug, service)
    assert data["starts_at"] == booking["start_at"]
    assert post(second, data).is_success
    assert post(a, {"employee_user_id": team[1][0]}, path=path + "/reassign").status_code == 409
    assert post(other, employee, path=path + "/reassign").status_code == 404
    current = next(r for r in a.get(API + "/admin/bookings").json() if r["id"] == booking["id"])
    assert current["employee_user_id"] == team[0][0]
    assert current["job_status"] == "assigned"


def test_foreign_shifts_and_missing_or_overnight_hours():
    a, c, team, booking, path = setup()
    slug = a.get(API + "/admin/business").json()["slug"]
    service = a.get(API + "/admin/services").json()[0]
    other, _ = owner()
    shifts = [dict(h, employee_user_id=team[0][0]) for h in HOURS]
    url = API + "/admin/hours"
    hours = dict(business_hours=HOURS, employee_hours=shifts)
    assert other.put(url, json=hours).status_code == 404
    assert c.put(url, json=hours).status_code == 403
    assert team[0][1].put(url, json=hours).status_code == 403
    shifts[0].update(opens_at="22:00", closes_at="02:00")
    assert a.put(url, json=hours).status_code == 422
    assert a.put(url, json=dict(business_hours=HOURS, employee_hours=[])).is_success
    assert not quote(c, slug, service)["slots"]
    assert a.get(API + path + "/candidates").json() == []
    assert a.get(API + "/admin/bookings").json()[0]["id"] == booking["id"]


def test_foreign_addresses_and_spoofed_identity():
    admin, customer_session, team, booking, path = setup()
    outsider, _ = owner()
    for session, url in [(outsider, "/admin/bookings"), (customer(), "/bookings/mine")]:
        response = session.get(API + url)
        assert response.status_code == 200
        assert booking["service_address"] not in response.text
    service = admin.get(API + "/admin/services").json()[0]
    slug = admin.get(API + "/admin/business").json()["slug"]
    data = payload(customer_session, slug, service)
    for field in ("actor_user_id", "business_id", "customer_user_id"):
        assert post(customer_session, {**data, field: str(uuid4())}).status_code == 422
