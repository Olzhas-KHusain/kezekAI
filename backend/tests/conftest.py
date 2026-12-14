import base64
import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

url = make_url(os.environ["TEST_DATABASE_URL"])
if not url.database.endswith("_test") or url.get_backend_name() != "postgresql":
    raise RuntimeError("Use a separate PostgreSQL database ending in _test")
schema = "run_" + uuid4().hex
engine = create_engine(url)
with engine.begin() as conn:
    conn.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
    conn.execute(text(f"CREATE SCHEMA {schema}"))
os.environ["DATABASE_URL"] = url.update_query_dict(
    {"options": f"-csearch_path={schema},public -ctimezone=UTC"}
).render_as_string(hide_password=False)
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET"] = uuid4().hex + uuid4().hex
os.environ["TELEGRAM_BOT_TOKEN"] = ""
os.environ["TELEGRAM_CHAT_ID"] = ""
os.environ["PAYMENTS_ENCRYPTION_KEY"] = base64.urlsafe_b64encode(
    b"kezekai-test-payments-key-32byte"
).decode()
os.environ["PAYMENTS_FAKE"] = "1"

from app.db import engine as app_engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def database():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        yield
    app_engine.dispose()
    with engine.begin() as conn:
        conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
    engine.dispose()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def check_contract(monkeypatch):
    from contract import validate_response

    send = TestClient.send

    def checked_send(self, request, **kwargs):
        response = send(self, request, **kwargs)
        validate_response(response)
        return response

    monkeypatch.setattr(TestClient, "send", checked_send)
