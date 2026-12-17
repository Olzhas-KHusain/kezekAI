from uuid import uuid4

from test_reserve import API, customer, post
from test_workflow import confirmed


def test_client_and_business_history(client):
    admin, client, staff, booking, path, url = confirmed()
    client_id = client.get(API + "/auth/me").json()["id"]
    assert post(staff, {"status": "in_progress"}, uuid4().hex, url).is_success
    assert post(staff, {"status": "completed"}, uuid4().hex, url).is_success

    history = client.get(API + "/history/bookings")
    assert history.status_code == 200
    rows = history.json()
    assert len(rows) == 1
    assert rows[0]["id"] == booking["id"]
    assert rows[0]["status"] == "completed"
    assert rows[0]["business_name"]
    assert rows[0]["service_name"] == booking["service_name"]
    assert rows[0]["total_price_kzt"] == booking["total_price_kzt"]
    assert client.get(API + "/bookings/mine").json()[0]["status"] == "completed"

    clients = admin.get(API + "/admin/clients")
    assert clients.status_code == 200, clients.text
    mine = next(c for c in clients.json() if c["user_id"] == client_id)
    assert mine["visits_completed"] == 1
    assert mine["visits_cancelled"] == 0
    assert mine["visits_total"] == 1
    assert mine["total_spent_kzt"] == booking["total_price_kzt"]
    assert mine["next_visit_at"] is None

    bookings = admin.get(API + f"/admin/clients/{client_id}/bookings")
    assert bookings.status_code == 200
    assert [b["id"] for b in bookings.json()] == [booking["id"]]
    assert bookings.json()[0]["customer_name"]
    assert client.get(API + "/admin/clients").status_code == 403
    outsider, _ = customer(), None
    assert outsider.get(API + f"/admin/clients/{client_id}/bookings").status_code == 403


def test_cancelled_booking_appears_in_history(client):
    admin, client, staff, booking, path, url = confirmed()
    assert post(client, None, uuid4().hex, path[6:] + "/cancel").is_success
    rows = client.get(API + "/history/bookings").json()
    assert [r["status"] for r in rows] == ["cancelled"]
    client_id = client.get(API + "/auth/me").json()["id"]
    mine = next(
        c for c in admin.get(API + "/admin/clients").json() if c["user_id"] == client_id
    )
    assert mine["visits_completed"] == 0
    assert mine["total_spent_kzt"] == 0
    assert admin.get(API + f"/admin/clients/{mine['user_id']}/bookings").json()[0][
        "status"
    ] == "cancelled"
