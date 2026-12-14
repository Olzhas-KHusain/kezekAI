from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from test_owner import API, HOURS
from test_team import create_team


def tomorrow():
    return (datetime.now(ZoneInfo("Asia/Almaty")) + timedelta(days=1)).date().isoformat()


def quote(client, slug, service, extras=True):
    params = dict(day=tomorrow(), service_id=service["id"])
    if extras:
        params["addon_ids"] = [s["id"] for s in service["addons"]]
    r = client.get(API + "/public/businesses/" + slug + "/availability", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def test_slots(client):
    admin, slug, service, team = create_team(size=2)
    q = quote(client, slug, service)
    assert (q["total_price_kzt"], q["duration_minutes"]) == (15000, 120)
    assert len(q["slots"]) == 40
    assert list(q["slots"][0]) == ["starts_at"]
    for index in [0, 1]:
        for close, allowed in [("12:15", True), ("12:14", False)]:
            hours = [dict(h, opens_at="10:00", closes_at=close) for h in HOURS]
            shifts = [
                dict(h, employee_user_id=uid)
                for uid, _ in team
                for h in (hours if index else HOURS)
            ]
            assert admin.put(
                API + "/admin/hours",
                json=dict(business_hours=HOURS if index else hours, employee_hours=shifts),
            ).is_success
            assert bool(quote(client, slug, service)["slots"]) == allowed
    for uid, _ in team:
        assert admin.put(
            API + "/admin/team/" + uid + "/services", json={"service_ids": []}
        ).is_success
    assert quote(client, slug, service)["slots"] == []
