from test_confirm import setup
from test_reserve import API, post, race
from test_slots import tomorrow


def test_reassign():
    a, c, team, b, path = setup(2)
    first, second = team

    def assign(emp, action="reassign"):
        return post(a, dict(employee_user_id=emp[0]), path=path + "/" + action)

    jobs = API + "/employee/jobs?day=" + tomorrow()
    assert assign(first, "confirm").is_success
    job = first[1].get(jobs).json()[0]
    assert assign(second).is_success
    assert first[1].get(jobs).json() == []
    assert second[1].get(jobs).json()[0]["id"] == job["id"]
    url = "/employee/jobs/" + job["id"] + "/status"
    assert post(first[1], dict(status="in_progress"), path=url).status_code == 404
    assert post(second[1], dict(status="in_progress"), path=url).is_success
    assert assign(first).status_code == 409



def test_assignment_change_or_start_but_never_both():
    admin, _, team, booking, path = setup(2)
    original, other = team
    assert post(admin, {"employee_user_id": original[0]}, path=path + "/confirm").is_success
    jobs = API + "/employee/jobs?day=" + tomorrow()
    job = original[1].get(jobs).json()[0]
    url = "/employee/jobs/" + job["id"] + "/status"
    change, start = race(
        lambda: post(admin, {"employee_user_id": other[0]}, path=path + "/reassign"),
        lambda: post(original[1], {"status": "in_progress"}, path=url),
    )
    assert (change.status_code, start.status_code) in [(200, 404), (409, 200)]
    winner, loser = (other, original) if change.is_success else (original, other)
    assert loser[1].get(jobs).json() == []
    card, = winner[1].get(jobs).json()
    row, = admin.get(API + "/admin/bookings").json()
    assert row["id"] == card["booking_id"] == booking["id"]
    assert row["employee_user_id"] == winner[0] == card["assigned_employee_user_id"]
    assert row["job_status"] == card["status"] == ("assigned" if change.is_success else "in_progress")
