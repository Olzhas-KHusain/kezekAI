from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text

from app import password_reset
from app.config import settings
from app.db import SessionLocal
from test_owner import API

TOKEN = "123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef"
USERNAME = "kezek_test_bot"
PASSWORD = "Aa123456"
NEW_PASSWORD = "Bb123456"


@pytest.fixture
def telegram(monkeypatch):
    for field, value in dict(
        telegram_bot_token=TOKEN,
        telegram_bot_username=USERNAME,
        telegram_api_base="https://api.telegram.test",
    ).items():
        monkeypatch.setattr(settings, field, value)


@pytest.fixture
def sent(monkeypatch):
    messages = []

    def fake_post(url, json=None, timeout=None):
        messages.append(json)
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})

    monkeypatch.setattr(password_reset.httpx, "post", fake_post)
    return messages


def account(client, chat_id=None, language="ru"):
    email = uuid4().hex + "@example.com"
    response = client.post(
        API + "/auth/register",
        json={"name": "Айгуль", "email": email, "password": PASSWORD},
    )
    assert response.status_code == 201, response.text
    user = response.json()["user"]
    if chat_id is not None:
        with SessionLocal.begin() as db:
            db.execute(
                text(
                    "INSERT INTO telegram_contacts (user_id, chat_id, consent_at) "
                    "VALUES (:user, :chat, now())"
                ),
                {"user": user["id"], "chat": chat_id},
            )
            db.execute(
                text("UPDATE users SET telegram_language=:lang WHERE id=:user"),
                {"lang": language, "user": user["id"]},
            )
    return user, email


def request_reset(client, email):
    return client.post(API + "/auth/password/reset", json={"email": email})


def code_for(client, email):
    response = client.post(API + "/auth/password/reset/test-code", json={"email": email})
    assert response.status_code == 200, response.text
    return response.json()["code"]


def confirm(client, email, code, password=NEW_PASSWORD):
    return client.post(
        API + "/auth/password/reset/confirm",
        json={"email": email, "code": code, "password": password},
    )


def test_code_is_sent_to_the_linked_chat(client, telegram, sent):
    user, email = account(client, chat_id=9001)
    response = request_reset(client, email)
    assert response.status_code == 202, response.text
    assert response.json() == {"status": "sent"}
    code = code_for(client, email)
    assert len(code) == 6 and code.isdigit()
    assert len(sent) == 1
    assert sent[0]["chat_id"] == 9001
    assert code in sent[0]["text"]
    assert "Код для смены пароля KezekAI" in sent[0]["text"]


def test_message_uses_the_selected_telegram_language(client, telegram, sent):
    user, email = account(client, chat_id=9010, language="kk")
    assert request_reset(client, email).status_code == 202
    code = code_for(client, email)
    assert len(sent) == 1
    assert code in sent[0]["text"]
    assert "құпиясөзін өзгерту коды" in sent[0]["text"]


def test_unknown_email_gets_the_same_answer(client, telegram, sent):
    response = request_reset(client, "unknown-" + uuid4().hex + "@example.com")
    assert response.status_code == 202
    assert response.json() == {"status": "sent"}
    assert sent == []


def test_account_without_telegram_gets_no_message_in_production(
    client, telegram, sent, monkeypatch
):
    monkeypatch.setattr(settings, "app_env", "production")
    user, email = account(client)
    response = request_reset(client, email)
    assert response.status_code == 202
    assert sent == []
    assert client.post(
        API + "/auth/password/reset/test-code", json={"email": email}
    ).status_code == 404


def test_test_code_endpoint_is_hidden_outside_test_env(client, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    response = client.post(API + "/auth/password/reset/test-code", json={"email": "a@b.kz"})
    assert response.status_code == 404


def test_request_is_rate_limited(client, telegram, sent):
    user, email = account(client, chat_id=9002)
    for _ in range(settings.password_reset_requests_per_window):
        assert request_reset(client, email).status_code == 202
        assert code_for(client, email)
    fourth = request_reset(client, email)
    assert fourth.status_code == 202
    assert fourth.json() == {"status": "sent"}
    assert len(sent) == settings.password_reset_requests_per_window


def test_confirm_changes_the_password(client, telegram, sent):
    user, email = account(client, chat_id=9003)
    assert request_reset(client, email).status_code == 202
    code = code_for(client, email)
    changed = confirm(client, email, code)
    assert changed.status_code == 200, changed.text
    assert changed.json() == {"status": "changed"}
    assert client.post(
        API + "/auth/token", json={"email": email, "password": PASSWORD}
    ).status_code == 401
    assert client.post(
        API + "/auth/token", json={"email": email, "password": NEW_PASSWORD}
    ).is_success


def test_code_cannot_be_used_twice(client, telegram, sent):
    user, email = account(client, chat_id=9004)
    request_reset(client, email)
    code = code_for(client, email)
    assert confirm(client, email, code).status_code == 200
    assert confirm(client, email, code, password="Cc123456").status_code == 401


def test_new_request_invalidates_the_previous_code(client, telegram, sent):
    user, email = account(client, chat_id=9011)
    request_reset(client, email)
    first = code_for(client, email)
    request_reset(client, email)
    second = code_for(client, email)
    assert confirm(client, email, first).status_code == 401
    assert confirm(client, email, second).status_code == 200


def test_expired_code_is_rejected(client, telegram, sent):
    user, email = account(client, chat_id=9005)
    request_reset(client, email)
    code = code_for(client, email)
    with SessionLocal.begin() as db:
        db.execute(
            text(
                "UPDATE password_resets SET expires_at=now() - interval '1 minute' "
                "WHERE user_id=:user"
            ),
            {"user": user["id"]},
        )
    assert confirm(client, email, code).status_code == 401


def test_guessing_burns_the_code(client, telegram, sent):
    user, email = account(client, chat_id=9006)
    request_reset(client, email)
    code = code_for(client, email)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(settings.password_reset_max_attempts):
        assert confirm(client, email, wrong).status_code == 401
    assert confirm(client, email, code).status_code == 401


def test_confirm_requires_a_known_account(client, telegram, sent):
    assert confirm(client, "unknown@example.com", "123456").status_code == 401


def test_change_password_requires_current_password(client):
    user, email = account(client)
    assert client.post(
        API + "/auth/password/change",
        json={"current_password": "not-my-pass", "new_password": NEW_PASSWORD},
    ).status_code == 401


def test_change_password_rejects_the_same_password(client):
    user, email = account(client)
    assert client.post(
        API + "/auth/password/change",
        json={"current_password": PASSWORD, "new_password": PASSWORD},
    ).status_code == 422


def test_change_password_switches_the_login(client):
    user, email = account(client)
    changed = client.post(
        API + "/auth/password/change",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json() == {"status": "changed"}
    assert client.post(
        API + "/auth/token", json={"email": email, "password": PASSWORD}
    ).status_code == 401
    assert client.post(
        API + "/auth/token", json={"email": email, "password": NEW_PASSWORD}
    ).is_success
