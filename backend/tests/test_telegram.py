import hashlib
import json
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import text
from test_confirm import setup
from test_owner import API, owner
from test_reserve import post

from app.config import settings
from app.db import SessionLocal
from app.integrations.telegram_worker import apply_update, deliver_one, poll_once

TOKEN = "123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef"
USERNAME = "kezek_test_bot"


def enable(monkeypatch):
    for field, value in dict(
        telegram_bot_token=TOKEN,
        telegram_bot_username=USERNAME,
        telegram_api_base="https://api.telegram.test",
        telegram_reminder_minutes=1,
    ).items():
        monkeypatch.setattr(settings, field, value)


START_DONE = {
    "ru": "Telegram подключён. Уведомления о записях включены. Отключить: /stop. Язык: /language.",
    "kk": "Telegram қосылды. Жазылулар туралы хабарламалар қосулы. Өшіру: /stop. Тіл: /language.",
    "en": "Telegram connected. Booking notifications are on. Turn off: /stop. Language: /language.",
}


def start_link(account, language=None):
    if language:
        response = account.post(API + "/notifications/telegram/link", json={"language": language})
    else:
        response = account.post(API + "/notifications/telegram/link")
    assert response.is_success, response.text
    url = response.json()["url"]
    assert url.startswith("https://t.me/" + USERNAME + "?start=")
    return url, parse_qs(urlsplit(url).query)["start"][0]


def start_chat(code, chat_id, language_code=None):
    message = {
        "chat": {"id": chat_id, "type": "private"},
        "text": "/start " + code,
    }
    if language_code:
        message["from"] = {"language_code": language_code}
    with SessionLocal.begin() as db:
        return apply_update(db, {"update_id": 1, "message": message})


def stop_chat(chat_id):
    with SessionLocal.begin() as db:
        return apply_update(
            db,
            {
                "update_id": 2,
                "message": {
                    "chat": {"id": chat_id, "type": "private"},
                    "text": "/stop",
                },
            },
        )


def subscribe(account, chat_id, language="ru"):
    _, code = start_link(account, language=language)
    assert start_chat(code, chat_id) == START_DONE[language]


def user_id(email):
    with SessionLocal.begin() as db:
        return db.scalar(text("SELECT id FROM users WHERE email=:email"), {"email": email})


def set_link(email, digest):
    with SessionLocal.begin() as db:
        db.execute(
            text(
                "UPDATE telegram_contacts SET link_hash=:digest, expires_at=now()+interval '10 minutes' WHERE user_id=:uid"
            ),
            {"digest": digest, "uid": user_id(email)},
        )


def test_telegram_config(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", "")
    monkeypatch.setattr(settings, "telegram_bot_username", "")
    assert not settings.telegram_enabled
    monkeypatch.setattr(settings, "telegram_bot_token", "bad")
    monkeypatch.setattr(settings, "telegram_bot_username", USERNAME)
    assert not settings.telegram_enabled
    monkeypatch.setattr(settings, "telegram_bot_token", TOKEN)
    monkeypatch.setattr(settings, "telegram_bot_username", "bad name!")
    assert not settings.telegram_enabled
    enable(monkeypatch)
    assert settings.telegram_enabled


def test_telegram_disabled(client):
    account, _ = owner()
    assert account.get(API + "/notifications/telegram").json() == {
        "available": False,
        "subscribed": False,
        "language": "ru",
    }
    assert account.post(API + "/notifications/telegram/link").status_code == 503
    assert account.post(API + "/notifications/telegram/unsubscribe").json() == {
        "subscribed": False
    }


def test_subscription_flow(client, monkeypatch):
    enable(monkeypatch)
    account, data = owner()
    assert account.get(API + "/notifications/telegram").json() == {
        "available": True,
        "subscribed": False,
        "language": "ru",
    }
    url, code = start_link(account)
    assert url == "https://t.me/" + USERNAME + "?start=" + code
    with SessionLocal.begin() as db:
        row = db.scalar(
            text("SELECT link_hash FROM telegram_contacts WHERE user_id=:uid"),
            {"uid": user_id(data["email"])},
        )
    digest = hashlib.sha256(code.encode()).hexdigest()
    assert row == digest
    assert row != code
    assert account.get(API + "/notifications/telegram").json()["subscribed"] is False

    assert start_chat(code, 1001).startswith("Telegram подключён")
    assert account.get(API + "/notifications/telegram").json()["subscribed"] is True
    assert start_chat(code, 1002).startswith("Ссылка недействительна")

    _, fresh_code = start_link(account)
    assert fresh_code != code
    assert account.post(API + "/notifications/telegram/unsubscribe").json() == {
        "subscribed": False
    }
    assert account.get(API + "/notifications/telegram").json()["subscribed"] is False
    assert account.post(API + "/notifications/telegram/unsubscribe").is_success
    with SessionLocal.begin() as db:
        assert db.scalar(text("SELECT count(*) FROM telegram_contacts WHERE chat_id=1001")) == 0


def test_apply_update_edge_cases(monkeypatch):
    enable(monkeypatch)
    first, first_data = owner()
    second, second_data = owner()
    _, first_code = start_link(first)
    _, second_code = start_link(second)

    assert "недействительна" in start_chat("unknown-code", 2001)
    assert first.get(API + "/notifications/telegram").json()["subscribed"] is False

    with SessionLocal.begin() as db:
        db.execute(
            text(
                "UPDATE telegram_contacts SET expires_at=now()-interval '1 minute' WHERE user_id=:uid"
            ),
            {"uid": user_id(first_data["email"])},
        )
    assert "недействительна" in start_chat(first_code, 2001)
    assert first.get(API + "/notifications/telegram").json()["subscribed"] is False

    # Fresh code, then bind chat 2002 to the first account.
    _, first_code = start_link(first)
    assert start_chat(first_code, 2002).startswith("Telegram подключён")
    # Second user's fresh code attempts to use the chat already bound to first.
    _, second_code = start_link(second)
    assert start_chat(second_code, 2002) == "Этот чат Telegram уже подключён к другому аккаунту."
    assert second.get(API + "/notifications/telegram").json()["subscribed"] is False
    assert first.get(API + "/notifications/telegram").json()["subscribed"] is True

    # The failed attempt consumed nothing: second can still link another chat.
    assert start_chat(second_code, 2004).startswith("Telegram подключён")
    assert second.get(API + "/notifications/telegram").json()["subscribed"] is True

    # Unknown text and commands from groups do not change subscriptions.
    with SessionLocal.begin() as db:
        assert (
            apply_update(
                db,
                {"message": {"chat": {"id": 2002, "type": "private"}, "text": "привет"}},
            )
            is None
        )
        assert (
            apply_update(
                db,
                {"message": {"chat": {"id": 2002, "type": "group"}, "text": "/stop"}},
            )
            is None
        )
    assert first.get(API + "/notifications/telegram").json()["subscribed"] is True

    assert stop_chat(2002) == "Уведомления отключены."
    assert stop_chat(2002) == "Уведомления отключены."
    assert first.get(API + "/notifications/telegram").json()["subscribed"] is False

    with SessionLocal.begin() as db:
        reply = apply_update(
            db,
            {"message": {"chat": {"id": 2003, "type": "private"}, "text": "/start"}},
        )
    assert "откройте ссылку" in reply.casefold()


def test_language_selection(client, monkeypatch):
    enable(monkeypatch)
    account, data = owner()
    assert account.get(API + "/notifications/telegram").json()["language"] == "ru"
    assert account.post(
        API + "/notifications/telegram/language", json={"language": "kk"}
    ).json() == {"language": "kk"}
    assert account.get(API + "/notifications/telegram").json()["language"] == "kk"
    assert account.post(
        API + "/notifications/telegram/language", json={"language": "de"}
    ).status_code == 422
    assert account.get(API + "/notifications/telegram").json()["language"] == "kk"

    _, code = start_link(account, language="en")
    assert account.get(API + "/notifications/telegram").json()["language"] == "en"
    assert start_chat(code, 6001) == START_DONE["en"]

    def say(chat_id, body, language_code=None):
        message = {"chat": {"id": chat_id, "type": "private"}, "text": body}
        if language_code:
            message["from"] = {"language_code": language_code}
        with SessionLocal.begin() as db:
            return apply_update(db, {"message": message})

    assert say(6001, "/language") == (
        "Message language: English. Change: /language ru, /language kk or /language en."
    )
    assert say(6001, "/language kz") == "Хабарлама тілі өзгертілді: Қазақша."
    assert account.get(API + "/notifications/telegram").json()["language"] == "kk"
    assert say(6001, "/lang") == (
        "Хабарлама тілі: Қазақша. Өзгерту: /language ru, /language kk немесе /language en."
    )
    assert say(6001, "/language xx") == "Белгісіз тіл. Қолжетімді: ru, kk (kz), en."
    assert say(6001, "/lang ru") == "Язык сообщений изменён: Русский."
    assert account.get(API + "/notifications/telegram").json()["language"] == "ru"

    # Unlinked chats get a hint in the Telegram client language.
    assert "not connected" in say(6002, "/language", "en").lower()
    assert "қосылған жоқ" in say(6002, "/language", "kk-KZ")
    assert "подключён" in say(6002, "/lang", "ru-RU")
    assert "not connected" in say(6002, "/lang en", "ru-RU").lower()
    with SessionLocal.begin() as db:
        assert db.scalar(text("SELECT count(*) FROM telegram_contacts WHERE chat_id=6002")) == 0


def test_delivery_uses_selected_language(client, monkeypatch):
    enable(monkeypatch)
    sent = []

    def receive(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 66}})

    admin, customer_account, team, booking, path = setup()
    subscribe(customer_account, 6101, language="kk")
    assert post(admin, {"employee_user_id": team[0][0]}, path=path + "/confirm").is_success
    with httpx.Client(transport=httpx.MockTransport(receive)) as transport:
        assert deliver_one(transport)
    assert sent[-1]["chat_id"] == 6101
    assert "Жазылу расталды" in sent[-1]["text"]
    assert "KezekAI" in sent[-1]["text"]

    admin, customer_account, team, booking, path = setup()
    subscribe(customer_account, 6201, language="en")
    assert post(admin, {"employee_user_id": team[0][0]}, path=path + "/confirm").is_success
    with httpx.Client(transport=httpx.MockTransport(receive)) as transport:
        assert deliver_one(transport)
    assert sent[-1]["chat_id"] == 6201
    assert "Booking confirmed" in sent[-1]["text"]


def test_poll_once_handles_update(monkeypatch):
    enable(monkeypatch)
    account, _ = owner()
    _, code = start_link(account)
    calls = []

    def receive(request):
        calls.append(request)
        if request.url.path.endswith("/getUpdates"):
            return httpx.Response(
                200,
                json={
                    "ok": True,
                    "result": [
                        {
                            "update_id": 41,
                            "message": {
                                "chat": {"id": 3001, "type": "private"},
                                "text": "/start " + code,
                            },
                        }
                    ],
                },
            )
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 7}})

    with httpx.Client(transport=httpx.MockTransport(receive)) as client:
        assert poll_once(client) == 1
    assert any(c.url.path.endswith("/sendMessage") for c in calls)
    assert account.get(API + "/notifications/telegram").json()["subscribed"] is True
    with SessionLocal.begin() as db:
        assert (
            db.scalar(text("SELECT update_offset FROM telegram_bot_state WHERE id=1")) == 42
        )


def test_poll_once_reports_conflict(monkeypatch, capsys):
    enable(monkeypatch)

    def conflict(request):
        return httpx.Response(
            409,
            json={
                "ok": False,
                "description": "Conflict: terminated by other getUpdates request",
            },
        )

    with httpx.Client(transport=httpx.MockTransport(conflict)) as client:
        assert poll_once(client) == 0
    assert "409 Conflict" in capsys.readouterr().out


@pytest.mark.parametrize("cancel_before_reminder", [False, True])
def test_delivery_and_reminder(client, monkeypatch, cancel_before_reminder):
    enable(monkeypatch)
    admin, customer_account, team, booking, path = setup()
    admin_chat, customer_chat = (4101, 4102) if cancel_before_reminder else (4001, 4002)
    subscribe(admin, admin_chat)
    subscribe(customer_account, customer_chat)
    assert post(admin, {"employee_user_id": team[0][0]}, path=path + "/confirm").is_success
    sent = []

    def receive(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 55}})

    with httpx.Client(transport=httpx.MockTransport(receive)) as transport:
        assert deliver_one(transport)
        assert sent[-1]["chat_id"] == customer_chat
        assert "Запись подтверждена" in sent[-1]["text"]
        assert "Arman" in sent[-1]["text"]
        assert "KezekAI" in sent[-1]["text"]
        assert not deliver_one(transport)
        with SessionLocal.begin() as db:
            scope = f"user_id=(SELECT user_id FROM telegram_contacts WHERE chat_id={customer_chat})"
            assert (
                db.scalar(
                    text(
                        f"SELECT count(*) FROM telegram_deliveries WHERE kind='reminder' AND status='pending' AND {scope}"
                    )
                )
                == 1
            )
            assert (
                db.scalar(
                    text(
                        f"SELECT provider_id FROM telegram_deliveries WHERE kind='confirmed' AND {scope}"
                    )
                )
                == "55"
            )
            db.execute(
                text(
                    f"UPDATE telegram_deliveries SET due_at=now() WHERE kind='reminder' AND {scope}"
                )
            )
        if not cancel_before_reminder:
            assert deliver_one(transport)
            assert "Напоминание о записи" in sent[-1]["text"]
            assert sent[-1]["chat_id"] == customer_chat
        else:
            key = uuid4().hex
            for _ in range(2):
                assert post(customer_account, None, key, path[6:] + "/cancel").is_success
            while deliver_one(transport):
                pass
        if not cancel_before_reminder:
            key = uuid4().hex
            for _ in range(2):
                assert post(customer_account, None, key, path[6:] + "/cancel").is_success
            while deliver_one(transport):
                pass
        assert sent[-1]["chat_id"] == admin_chat
        assert "Запись отменена" in sent[-1]["text"]
        assert not deliver_one(transport)


def test_retry_and_failures(monkeypatch):
    enable(monkeypatch)

    def make_booking(chat_id):
        admin, customer_account, team, booking, path = setup()
        subscribe(customer_account, chat_id)
        assert post(admin, {"employee_user_id": team[0][0]}, path=path + "/confirm").is_success
        return admin, customer_account, path

    def confirmed(chat_id):
        return (
            f"SELECT d.{{field}} FROM telegram_deliveries d "
            "JOIN telegram_contacts c ON c.user_id=d.user_id "
            f"WHERE c.chat_id={chat_id} AND d.kind='confirmed'"
        )

    make_booking(5001)
    responses = [
        httpx.Response(429, json={"ok": False, "parameters": {"retry_after": 7}}),
        httpx.Response(403, json={"ok": False, "description": "Forbidden"}),
    ]

    with httpx.Client(transport=httpx.MockTransport(lambda request: responses.pop(0))) as transport:
        assert deliver_one(transport)
        with SessionLocal.begin() as db:
            row = (
                db.execute(
                    text(
                        "SELECT d.status, d.attempts, d.due_at > now() + interval '5 seconds' AS delayed "
                        "FROM telegram_deliveries d JOIN telegram_contacts c ON c.user_id=d.user_id "
                        "WHERE c.chat_id=5001 AND d.kind='confirmed'"
                    )
                )
                .mappings()
                .one()
            )
        assert row["status"] == "pending"
        assert row["attempts"] == 1
        assert row["delayed"] is True
        with SessionLocal.begin() as db:
            db.execute(
                text(
                    "UPDATE telegram_deliveries d SET due_at=now() FROM telegram_contacts c "
                    "WHERE c.user_id=d.user_id AND c.chat_id=5001 AND d.kind='confirmed' AND d.status='pending'"
                )
            )
        assert deliver_one(transport)
        with SessionLocal.begin() as db:
            assert (
                db.scalar(
                    text(
                        "SELECT d.status FROM telegram_deliveries d "
                        "JOIN telegram_contacts c ON c.user_id=d.user_id "
                        "WHERE c.chat_id=5001 AND d.kind='confirmed'"
                    )
                )
                == "failed"
            )
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM telegram_deliveries d "
                        "JOIN telegram_contacts c ON c.user_id=d.user_id "
                        "WHERE c.chat_id=5001 AND d.kind='confirmed' AND d.status='pending'"
                    )
                )
                == 0
            )

    make_booking(5002)

    def broken(request):
        raise httpx.ConnectError("network down")

    with httpx.Client(transport=httpx.MockTransport(broken)) as transport:
        assert deliver_one(transport)
        with SessionLocal.begin() as db:
            assert (
                db.scalar(
                    text(
                        "SELECT d.status FROM telegram_deliveries d "
                        "JOIN telegram_contacts c ON c.user_id=d.user_id "
                        "WHERE c.chat_id=5002 AND d.kind='confirmed'"
                    )
                )
                == "uncertain"
            )

    make_booking(5003)
    with SessionLocal.begin() as db:
        db.execute(
            text(
                "UPDATE users SET active=false WHERE id=(SELECT user_id FROM telegram_contacts WHERE chat_id=5003)"
            )
        )
    ok = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})
    )
    with httpx.Client(transport=ok) as transport:
        assert deliver_one(transport)
    with SessionLocal.begin() as db:
        assert (
            db.scalar(
                text(
                    "SELECT d.status FROM telegram_deliveries d "
                    "JOIN telegram_contacts c ON c.user_id=d.user_id "
                    "WHERE c.chat_id=5003 AND d.kind='confirmed'"
                )
            )
            == "skipped"
        )
