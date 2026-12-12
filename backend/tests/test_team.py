from uuid import uuid4

from fastapi.testclient import TestClient
from test_owner import API, HOURS, owner

from app.main import app


def create_team(template="cleaning", size=1):
    admin, data = owner(
        "at_customer" if template == "cleaning" else "at_business", template=template
    )
    service = admin.get(API + "/admin/services").json()[0]
    team = []
    for name in ["Асқар", "Данияр"][:size]:
        email = uuid4().hex + "@example.com"
        password = uuid4().hex
        response = admin.post(
            API + "/admin/team",
            json=dict(
                name=name, email=email, temporary_password=password, service_ids=[service["id"]]
            ),
        )
        assert response.status_code == 201, response.text
        staff = TestClient(app)
        assert staff.post(API + "/auth/token", json=dict(email=email, password=password)).is_success
        team.append((response.json()["id"], staff))
    shifts = [dict(employee_user_id=uid, **day) for uid, _ in team for day in HOURS]
    hours = dict(business_hours=HOURS, employee_hours=shifts)
    assert admin.put(API + "/admin/hours", json=hours).is_success
    assert admin.post(API + "/admin/business/publish").is_success
    return admin, data["slug"], service, team


def test_tenant_scoped_team(client):
    admin, slug, service, team = create_team()
    other, _ = owner()
    assert client.get(API + "/public/businesses/" + slug).is_success
    path = API + "/admin/team/" + team[0][0] + "/services"
    assert other.put(path, json={"service_ids": [service["id"]]}).status_code == 404
    assert admin.put(path, json={"service_ids": [str(uuid4())]}).status_code == 404
    assert (
        admin.put(
            API + "/admin/hours", json=dict(business_hours=[HOURS[0]] * 2, employee_hours=[])
        ).status_code
        == 422
    )
