import json
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from test_owner import API
from test_telegram import enable, subscribe

from app.config import settings
from app.db import SessionLocal
from app.integrations.telegram_worker import deliver_chat_one
from app.main import app


@pytest.fixture(autouse=True)
def clean_chat():
    with SessionLocal.begin() as db:
        db.execute(text("DELETE FROM chat_notifications"))
        db.execute(text("DELETE FROM chat_messages"))
        db.execute(text("DELETE FROM chat_conversations"))


def account(name):
    client = TestClient(app)
    email = uuid4().hex + "@example.com"
    response = client.post(
        API + "/auth/register",
        json={"name": name, "email": email, "password": uuid4().hex},
    )
    assert response.status_code == 201, response.text
    return client, email


def test_chat_between_any_users_and_unread(client):
    first, first_email = account("Алиса")
    second, second_email = account("Борис")
    outsider, _ = account("Посторонний")

    found = first.get(API + "/chat/users", params={"q": second_email[:8]})
    assert found.status_code == 200
    assert [row["name"] for row in found.json()] == ["Борис"]
    assert set(found.json()[0]) == {"id", "name", "role"}
    assert first.get(API + "/chat/users", params={"q": "x"}).status_code == 422

    second_id = second.get(API + "/auth/me").json()["id"]
    conversation = first.post(API + "/chat/conversations", json={"user_id": second_id})
    assert conversation.status_code == 200, conversation.text
    cid = conversation.json()["id"]
    assert conversation.json()["user"]["name"] == "Борис"
    assert conversation.json()["unread_count"] == 0

    sent = first.post(
        API + f"/chat/conversations/{cid}/messages", json={"body": "Привет, Борис!"}
    )
    assert sent.status_code == 201, sent.text
    assert sent.json()["body"] == "Привет, Борис!"
    assert first.post(
        API + f"/chat/conversations/{cid}/messages", json={"body": "   "}
    ).status_code == 422

    listed = second.get(API + "/chat/conversations").json()
    assert len(listed) == 1
    assert listed[0]["user"]["name"] == "Алиса"
    assert listed[0]["last_message"] == "Привет, Борис!"
    assert listed[0]["unread_count"] == 1

    assert outsider.get(API + f"/chat/conversations/{cid}/messages").status_code == 404
    assert outsider.post(
        API + f"/chat/conversations/{cid}/messages", json={"body": "Чужое"}
    ).status_code == 404
    assert second.post(
        API + "/chat/conversations",
        json={"user_id": second.get(API + "/auth/me").json()["id"]},
    ).status_code == 422

    messages = second.get(API + f"/chat/conversations/{cid}/messages")
    assert messages.status_code == 200
    assert [m["body"] for m in messages.json()] == ["Привет, Борис!"]
    assert messages.json()[0]["read_at"] is not None
    assert second.get(API + "/chat/conversations").json()[0]["unread_count"] == 0

    second.post(API + f"/chat/conversations/{cid}/messages", json={"body": "Привет!"})
    unread = first.get(API + "/chat/conversations").json()[0]
    assert unread["last_message"] == "Привет!"
    assert unread["unread_count"] == 1


def test_chat_reuses_conversation(client):
    first, _ = account("Алиса")
    second, _ = account("Борис")
    second_id = second.get(API + "/auth/me").json()["id"]
    one = first.post(API + "/chat/conversations", json={"user_id": second_id}).json()
    two = first.post(API + "/chat/conversations", json={"user_id": second_id}).json()
    assert one["id"] == two["id"]
    assert len(first.get(API + "/chat/conversations").json()) == 1


def test_chat_telegram_notification_has_sender_name_only(client, monkeypatch):
    enable(monkeypatch)
    first, _ = account("Алиса")
    second, _ = account("Борис")
    subscribed, _ = account("Подписанный")
    subscribe(subscribed, 8101)
    second_id = second.get(API + "/auth/me").json()["id"]
    subscribed_id = subscribed.get(API + "/auth/me").json()["id"]

    # No Telegram link means no queued notification.
    cid = first.post(API + "/chat/conversations", json={"user_id": second_id}).json()["id"]
    secret = "секретный текст сообщения"
    assert first.post(
        API + f"/chat/conversations/{cid}/messages", json={"body": secret}
    ).status_code == 201
    with SessionLocal.begin() as db:
        assert db.scalar(text("SELECT count(*) FROM chat_notifications")) == 0

    cid = first.post(API + "/chat/conversations", json={"user_id": subscribed_id}).json()["id"]
    assert first.post(
        API + f"/chat/conversations/{cid}/messages", json={"body": secret}
    ).status_code == 201
    with SessionLocal.begin() as db:
        row = db.execute(text("SELECT status, chat_id FROM chat_notifications")).one()
    assert row == ("pending", 8101)

    sent = []

    def receive(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 91}})

    with httpx.Client(transport=httpx.MockTransport(receive)) as transport:
        assert deliver_chat_one(transport)
        assert not deliver_chat_one(transport)
    assert len(sent) == 1
    assert sent[0]["chat_id"] == 8101
    assert sent[0]["text"] == (
        "Новое сообщение от Алиса в KezekAI. Откройте чат в личном кабинете. "
        "Отключить уведомления: /stop."
    )
    assert secret not in sent[0]["text"]
    with SessionLocal.begin() as db:
        assert db.scalar(
            text("SELECT status FROM chat_notifications ORDER BY created_at DESC LIMIT 1")
        ) == "accepted"


def test_chat_notification_uncheck_when_unsubscribed(client, monkeypatch):
    enable(monkeypatch)
    first, _ = account("Алиса")
    second, _ = account("Борис")
    subscribe(second, 8201)
    second_id = second.get(API + "/auth/me").json()["id"]
    cid = first.post(API + "/chat/conversations", json={"user_id": second_id}).json()["id"]
    assert first.post(
        API + f"/chat/conversations/{cid}/messages", json={"body": "Тайна"}
    ).status_code == 201
    assert second.post(API + "/notifications/telegram/unsubscribe").is_success
    sent = []
    with httpx.Client(
        transport=httpx.MockTransport(lambda request: sent.append(request) or httpx.Response(200))
    ) as transport:
        assert not deliver_chat_one(transport)
    assert sent == []
    with SessionLocal.begin() as db:
        assert db.scalar(text("SELECT status FROM chat_notifications")) == "skipped"
