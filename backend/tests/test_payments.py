import base64
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import text
from test_owner import API
from test_reserve import customer, payload, post
from test_slots import create_team

from app.config import Settings
from app.db import engine
from app.integrations.freedompay import make_signature
from app.payment_crypto import decrypt_secret, encrypt_secret

SECRET = "test_secret_key"


def configure(admin, secret=SECRET, test_mode=True):
    response = admin.put(
        API + "/admin/business/payments",
        json={"merchant_id": "12345", "secret": secret, "test_mode": test_mode},
    )
    assert response.status_code == 200, response.text
    return response


def set_payment(admin, service, mode, deposit=None):
    body = {
        "name": service["name"],
        "price_kzt": service["price_kzt"],
        "duration_minutes": service["duration_minutes"],
        "payment_mode": mode,
        "addons": [
            {
                "name": addon["name"],
                "price_kzt": addon["price_kzt"],
                "duration_minutes": addon["duration_minutes"],
            }
            for addon in service.get("addons", [])
        ],
    }
    if deposit is not None:
        body["deposit_kzt"] = deposit
    response = admin.put(API + "/admin/services/" + service["id"], json=body)
    assert response.status_code == 200, response.text
    return response.json()


def start(client, booking):
    response = client.post(API + "/bookings/" + booking["id"] + "/payment")
    assert response.status_code == 200, response.text
    return response.json()


def signed(payment, amount, testing=True):
    params = {
        "pg_order_id": str(payment["payment_id"]),
        "pg_payment_id": str(uuid4().int)[:18],
        "pg_amount": str(amount),
        "pg_currency": "KZT",
        "pg_description": "Order",
        "pg_result": "1",
        "pg_salt": "testsalt1",
    }
    if testing:
        params["pg_testing_mode"] = "1"
    params["pg_sig"] = make_signature("result", params, SECRET)
    return params


def test_signature_matches_documentation():
    params = {
        "pg_merchant_id": "12345",
        "pg_order_id": "order_1001",
        "pg_amount": "100",
        "pg_currency": "KZT",
        "pg_description": "Order #1001",
        "pg_salt": "a1b2c3d4",
    }
    assert (
        make_signature("init_payment.php", params, SECRET)
        == "b9ad75871668ca040f80f5f6b530e6ed"
    )


def test_full_payment_unblocks_admin_confirmation(client):
    admin, slug, service, team = create_team()
    configure(admin)
    service = set_payment(admin, service, "full")
    c = customer()
    booking = post(c, payload(c, slug, service)).json()
    assert booking["payment_status"] == "pending"
    assert booking["payment_required_kzt"] == 15000
    assert booking["payment_expires_at"]
    confirm = API + "/admin/bookings/" + booking["id"] + "/confirm"
    body = {"employee_user_id": team[0][0]}
    assert post(admin, body, path=confirm[len(API) :]).status_code == 409

    payment = start(c, booking)
    assert payment["status"] == "pending"
    assert payment["amount_kzt"] == 15000
    assert payment["redirect_url"].endswith("/pay/" + payment["payment_id"])

    result = c.post(
        API + "/payments/" + payment["payment_id"] + "/simulate",
        json={"result": "success"},
    )
    assert result.status_code == 200, result.text
    assert result.json()["booking_payment_status"] == "paid"
    mine = c.get(API + "/bookings/mine").json()
    assert mine[0]["payment_status"] == "paid" and mine[0]["paid_at"]
    assert post(admin, body, path=confirm[len(API) :]).status_code == 200


def test_deposit_and_hold_expiry(client):
    admin, slug, service, _ = create_team()
    configure(admin)
    service = set_payment(admin, service, "deposit", 3000)
    c = customer()
    booking = post(c, payload(c, slug, service)).json()
    assert booking["payment_required_kzt"] == 3000
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE bookings SET payment_expires_at = now() - interval '1 minute' "
                "WHERE id = :id"
            ),
            {"id": booking["id"]},
        )
    rows = admin.get(API + "/admin/bookings").json()
    row = next(item for item in rows if item["id"] == booking["id"])
    assert row["status"] == "cancelled"
    assert row["payment_status"] == "expired"
    assert c.get(API + "/bookings/mine").json()[0]["payment_status"] == "expired"
    assert c.post(API + "/bookings/" + booking["id"] + "/payment").status_code == 409


def test_deposit_validation():
    admin, slug, service, _ = create_team()
    path = API + "/admin/services/" + service["id"]
    base = {
        "name": service["name"],
        "price_kzt": service["price_kzt"],
        "duration_minutes": service["duration_minutes"],
        "addons": [
            {
                "name": addon["name"],
                "price_kzt": addon["price_kzt"],
                "duration_minutes": addon["duration_minutes"],
            }
            for addon in service["addons"]
        ],
    }
    assert admin.put(path, json=base | {"payment_mode": "deposit"}).status_code == 422
    assert (
        admin.put(
            path,
            json=base | {"payment_mode": "deposit", "deposit_kzt": service["price_kzt"] + 1},
        ).status_code
        == 422
    )
    assert (
        admin.put(path, json=base | {"payment_mode": "none", "deposit_kzt": 1000}).status_code
        == 422
    )


def test_signed_callback_is_idempotent_and_guards_amount(client):
    admin, slug, service, _ = create_team()
    configure(admin)
    service = set_payment(admin, service, "full")
    c = customer()
    booking = post(c, payload(c, slug, service)).json()
    payment = start(c, booking)
    params = signed(payment, payment["amount_kzt"])
    first = c.post(API + "/payments/freedompay/result", data=params)
    assert first.status_code == 200 and first.json() == {"pg_status": "ok"}
    assert c.get(API + "/bookings/mine").json()[0]["payment_status"] == "paid"
    repeat = c.post(API + "/payments/freedompay/result", data=params)
    assert repeat.json() == {"pg_status": "ok"}

    forged = dict(params, pg_sig="0" * 32)
    assert c.post(API + "/payments/freedompay/result", data=forged).status_code == 400


def test_callback_rejects_wrong_amount_and_live_mode(client):
    admin, slug, service, _ = create_team()
    configure(admin)
    service = set_payment(admin, service, "full")
    c = customer()
    booking = post(c, payload(c, slug, service)).json()
    payment = start(c, booking)
    wrong = signed(payment, payment["amount_kzt"] + 1)
    assert c.post(API + "/payments/freedompay/result", data=wrong).json() == {
        "pg_status": "rejected"
    }

    admin, slug, service, _ = create_team()
    configure(admin)
    service = set_payment(admin, service, "full")
    c = customer()
    booking = post(c, payload(c, slug, service)).json()
    payment = start(c, booking)
    live = signed(payment, payment["amount_kzt"], testing=False)
    assert c.post(API + "/payments/freedompay/result", data=live).json() == {
        "pg_status": "rejected"
    }


def test_payment_settings_never_return_the_secret(client):
    admin, _, _, _ = create_team()
    response = configure(admin)
    assert SECRET not in response.text
    body = response.json()
    assert body["secret_set"] is True and body["configured"] is True
    assert body["encryption_ready"] is True
    kept = admin.put(
        API + "/admin/business/payments",
        json={"merchant_id": "12345", "test_mode": True},
    )
    assert kept.json()["configured"] is True
    cleared = admin.put(
        API + "/admin/business/payments",
        json={"merchant_id": "12345", "test_mode": True, "secret": ""},
    )
    assert cleared.json()["configured"] is False
    assert admin.get(API + "/admin/integrations").json()["payments"] == "not_configured"


def test_customer_cancel_expires_pending_payment(client):
    admin, slug, service, _ = create_team()
    configure(admin)
    service = set_payment(admin, service, "full")
    c = customer()
    booking = post(c, payload(c, slug, service)).json()
    payment = start(c, booking)
    cancelled = c.post(
        API + "/bookings/" + booking["id"] + "/cancel",
        headers={"Idempotency-Key": uuid4().hex},
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["payment_status"] == "expired"
    assert (
        c.post(
            API + "/payments/" + payment["payment_id"] + "/simulate",
            json={"result": "success"},
        ).status_code
        == 409
    )


def test_simulator_is_scoped_to_the_owner(client):
    admin, slug, service, _ = create_team()
    configure(admin)
    service = set_payment(admin, service, "full")
    c = customer()
    booking = post(c, payload(c, slug, service)).json()
    payment = start(c, booking)
    stranger = customer()
    response = stranger.post(
        API + "/payments/" + payment["payment_id"] + "/simulate",
        json={"result": "success"},
    )
    assert response.status_code == 404


def test_production_ignores_fake_payments_and_rejects_bad_key():
    values = dict(
        app_env="production",
        web_origin="https://kezekai.kz",
        cookie_secure=True,
        jwt_secret="x" * 48,
        database_url="postgresql+psycopg://user@postgres/kezekai",
    )
    assert Settings(**values, payments_fake=True).payments_fake_enabled is False
    for key in ["not-base64!", base64.b64encode(b"short").decode()]:
        with pytest.raises(ValidationError):
            Settings(**values, payments_encryption_key=key)


def test_secret_encryption_roundtrip():
    token = encrypt_secret("super-secret")
    assert token != "super-secret"
    assert decrypt_secret(token) == "super-secret"
