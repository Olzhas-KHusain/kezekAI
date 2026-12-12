from test_confirm import setup
from test_reserve import API, post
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
