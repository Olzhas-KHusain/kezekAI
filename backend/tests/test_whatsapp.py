import hashlib
import hmac
import json
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text
from test_confirm import setup
from test_owner import API
from test_reserve import post

from app.config import settings
from app.db import SessionLocal
from app.integrations.whatsapp_worker import deliver_one


@pytest.mark.parametrize("cancel_before_reminder", [False, True])
def test_verified_contacts_reminders_and_cancellation(client, monkeypatch, cancel_before_reminder):
    for field, value in dict(
        whatsapp_access_token="fixture",
        whatsapp_phone_id="777",
        whatsapp_phone_number="77000000000",
        whatsapp_verify_token="fixture",
        whatsapp_app_secret="fixture",
        whatsapp_api_version="v27.0",
        whatsapp_template="test_booking",
        whatsapp_reminder_minutes=1,
    ).items():
        monkeypatch.setattr(settings, field, value)
    admin_phone = "77000000011" if cancel_before_reminder else "77000000001"
    customer_phone = "77000000012" if cancel_before_reminder else "77000000002"
    admin, customer, team, booking, path = setup()

    def incoming(message, phone):
        payload = {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "metadata": {"phone_number_id": "777"},
                                "messages": [{"from": phone, "text": {"body": message}}],
                            }
                        }
                    ]
                }
            ]
        }
        body = json.dumps(payload).encode()
        signature = hmac.new(b"fixture", body, hashlib.sha256).hexdigest()
        assert client.post("/api/whatsapp/webhook", content=body).status_code == 403
        assert client.post(
            "/api/whatsapp/webhook",
            content=body,
            headers={"X-Hub-Signature-256": "sha256=" + signature},
        ).is_success

    for account, phone in [(admin, admin_phone), (customer, customer_phone)]:
        result = account.post(API + "/notifications/whatsapp/link")
        assert result.is_success
        assert not account.get(API + "/notifications/whatsapp").json()["subscribed"]
        incoming(parse_qs(urlsplit(result.json()["url"]).query)["text"][0], phone)
        assert account.get(API + "/notifications/whatsapp").json()["subscribed"]
    assert post(admin, {"employee_user_id": team[0][0]}, path=path + "/confirm").is_success
    sent = []

    def receive(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"messages": [{"id": "fixture"}]})

    with httpx.Client(transport=httpx.MockTransport(receive)) as transport:
        assert deliver_one(transport)
        assert sent[-1]["to"] == customer_phone
        assert not deliver_one(transport)
        with SessionLocal.begin() as db:
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM whatsapp_deliveries WHERE kind='reminder' AND status='pending'"
                    )
                )
                == 1
            )
            db.execute(text("UPDATE whatsapp_deliveries SET due_at=now() WHERE kind='reminder'"))
        if not cancel_before_reminder:
            assert deliver_one(transport)
            assert "Напоминание" in str(sent[-1])
        key = uuid4().hex
        for _ in range(2):
            assert post(customer, None, key, path[6:] + "/cancel").is_success
        if cancel_before_reminder:
            assert deliver_one(transport)
            assert len(sent) == 1
        assert deliver_one(transport)
        assert sent[-1]["to"] == admin_phone
        assert not deliver_one(transport)
    incoming("СТОП", customer_phone)
    assert not customer.get(API + "/notifications/whatsapp").json()["subscribed"]
