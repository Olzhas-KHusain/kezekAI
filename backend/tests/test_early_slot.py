import json
from datetime import datetime
from uuid import uuid4

import httpx
from sqlalchemy import text
from test_reserve import customer, payload, post
from test_slots import create_team, quote
from test_telegram import enable, subscribe

from app.db import SessionLocal
from app.integrations.telegram_worker import deliver_one


def setup(size=1):
    admin, slug, service, team = create_team("barbershop", size=size)
    q = quote(admin, slug, service)
    first = q["slots"][0]["starts_at"]
    later = q["slots"][-1]["starts_at"]
    return admin, slug, service, team, first, later


def same_time(a, b):
    return datetime.fromisoformat(a) == datetime.fromisoformat(b)


def make_booking(account, slug, service, starts_at):
    body = payload(account, slug, service, travel=False)
    body["starts_at"] = starts_at
    response = post(account, body)
    assert response.status_code == 201, response.text
    return response.json()


def test_watch_offer_decline_and_accept():
    admin, slug, service, _, first, later = setup()
    early_customer = customer()
    waiting = customer()
    early = make_booking(early_customer, slug, service, first)
    target = make_booking(waiting, slug, service, later)

    assert waiting.put(f"/api/v1/bookings/{target['id']}/early-slot").json() == {
        "enabled": True
    }
    assert waiting.put(f"/api/v1/bookings/{target['id']}/early-slot").is_success
    state = waiting.get("/api/v1/early-slot").json()
    assert state["watching"] == [target["id"]]
    assert state["offers"] == []

    assert early_customer.put(f"/api/v1/bookings/{target['id']}/early-slot").status_code == 404
    foreign = customer()
    assert foreign.get("/api/v1/early-slot").json() == {"watching": [], "offers": []}

    cancel = post(
        early_customer, None, uuid4().hex, "/bookings/" + early["id"] + "/cancel"
    )
    assert cancel.is_success
    offers = waiting.get("/api/v1/early-slot").json()["offers"]
    assert len(offers) == 1
    offer = offers[0]
    assert offer["booking_id"] == target["id"]
    assert same_time(offer["new_start_at"], first)

    assert foreign.post(
        f"/api/v1/early-slot/offers/{offer['id']}/accept"
    ).status_code == 404
    assert waiting.post(f"/api/v1/early-slot/offers/{offer['id']}/decline").json() == {
        "status": "declined"
    }
    assert waiting.get("/api/v1/early-slot").json() == {
        "watching": [target["id"]],
        "offers": [],
    }
    assert waiting.post(f"/api/v1/early-slot/offers/{offer['id']}/accept").status_code == 409

    again = make_booking(early_customer, slug, service, first)
    assert post(
        early_customer, None, uuid4().hex, "/bookings/" + again["id"] + "/cancel"
    ).is_success
    offers = waiting.get("/api/v1/early-slot").json()["offers"]
    assert len(offers) == 1
    accepted = waiting.post(f"/api/v1/early-slot/offers/{offers[0]['id']}/accept")
    assert accepted.status_code == 200, accepted.text
    assert same_time(accepted.json()["start_at"], first)
    assert accepted.json()["status"] == target["status"]
    repeat = waiting.post(f"/api/v1/early-slot/offers/{offers[0]['id']}/accept")
    assert repeat.status_code == 200
    assert same_time(repeat.json()["start_at"], first)
    assert waiting.get("/api/v1/early-slot").json() == {"watching": [], "offers": []}

    slots = admin.get(
        "/api/v1/public/businesses/" + slug + "/availability",
        params={"day": later[:10], "service_id": service["id"]},
    ).json()["slots"]
    starts = [slot["starts_at"] for slot in slots]
    assert not any(same_time(value, first) for value in starts)
    assert any(same_time(value, later) for value in starts)


def test_offer_expires_and_is_not_created_without_watch():
    admin, slug, service, _, first, later = setup()
    early_customer = customer()
    other = customer()
    waiting = customer()
    early = make_booking(early_customer, slug, service, first)
    target = make_booking(waiting, slug, service, later)

    assert post(
        early_customer, None, uuid4().hex, "/bookings/" + early["id"] + "/cancel"
    ).is_success
    assert waiting.get("/api/v1/early-slot").json()["offers"] == []
    assert other.get("/api/v1/early-slot").json()["offers"] == []

    assert waiting.put(f"/api/v1/bookings/{target['id']}/early-slot").is_success
    assert waiting.delete(f"/api/v1/bookings/{target['id']}/early-slot").json() == {
        "enabled": False
    }
    assert waiting.get("/api/v1/early-slot").json()["watching"] == []

    second = make_booking(early_customer, slug, service, first)
    assert post(
        early_customer, None, uuid4().hex, "/bookings/" + second["id"] + "/cancel"
    ).is_success
    assert waiting.get("/api/v1/early-slot").json()["offers"] == []

    assert waiting.put(f"/api/v1/bookings/{target['id']}/early-slot").is_success
    third = make_booking(early_customer, slug, service, first)
    assert post(
        early_customer, None, uuid4().hex, "/bookings/" + third["id"] + "/cancel"
    ).is_success
    offer = waiting.get("/api/v1/early-slot").json()["offers"][0]
    with SessionLocal.begin() as db:
        db.execute(
            text("UPDATE early_slot_offers SET expires_at=now()-interval '1 minute' WHERE id=:id"),
            {"id": offer["id"]},
        )
    assert waiting.get("/api/v1/early-slot").json()["offers"] == []
    assert waiting.post(f"/api/v1/early-slot/offers/{offer['id']}/accept").status_code == 409

    cancelled = waiting.get("/api/v1/bookings/mine").json()[0]
    assert post(
        waiting, None, uuid4().hex, "/bookings/" + cancelled["id"] + "/cancel"
    ).is_success
    assert waiting.put(f"/api/v1/bookings/{cancelled['id']}/early-slot").status_code == 409


def test_early_offer_telegram_uses_new_time(monkeypatch):
    enable(monkeypatch)
    admin, slug, service, _, first, later = setup()
    early_customer = customer()
    waiting = customer()
    subscribe(waiting, 9101)
    early = make_booking(early_customer, slug, service, first)
    target = make_booking(waiting, slug, service, later)
    assert waiting.put(f"/api/v1/bookings/{target['id']}/early-slot").is_success
    assert post(
        early_customer, None, uuid4().hex, "/bookings/" + early["id"] + "/cancel"
    ).is_success
    sent = []

    def receive(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 77}})

    with httpx.Client(transport=httpx.MockTransport(receive)) as transport:
        assert deliver_one(transport)
    assert len(sent) == 1
    assert sent[0]["chat_id"] == 9101
    assert "Освободилось время раньше" in sent[0]["text"]
    expected = datetime.fromisoformat(first).strftime("%d.%m.%Y %H:%M")
    assert expected in sent[0]["text"]
