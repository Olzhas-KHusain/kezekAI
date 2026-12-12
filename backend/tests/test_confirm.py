from test_reserve import API, create_team, customer, payload, post
from test_slots import tomorrow


def setup(size=1):
    a, slug, s, team = create_team(size=size)
    c = customer()
    b = post(c, payload(c, slug, s)).json()
    path = "/admin/bookings/" + b["id"]
    return a, c, team, b, path


def test_confirm():
    a, c, team, b, path = setup()
    select = {"employee_user_id": team[0][0]}
    assert a.get(API + path + "/candidates").json()[0]["employee_user_id"] == team[0][0]
    assert post(a, select, path=path + "/confirm").json()["job_status"] == "assigned"
    assert post(a, select, path=path + "/confirm").is_success
    assert len(team[0][1].get(API + "/employee/jobs?day=" + tomorrow()).json()) == 1
    assert c.get(API + "/bookings/mine").json()[0]["status"] == "confirmed"
