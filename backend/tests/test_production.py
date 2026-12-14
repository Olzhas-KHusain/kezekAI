import pytest
from pydantic import ValidationError
from test_owner import API, owner

from app.config import Settings, settings
from app.seed_demo import main as seed


def test_production_requires_explicit_runtime_configuration(monkeypatch):
    values = dict(
        app_env="production",
        web_origin="https://kezekai.kz",
        cookie_secure=True,
        jwt_secret="x" * 48,
        database_url="postgresql+psycopg://user@postgres/kezekai",
    )
    assert Settings(**values).app_env == "production"
    for invalid in [
        dict(web_origin="http://kezekai.kz"),
        dict(cookie_secure=False),
        dict(jwt_secret=Settings.model_fields["jwt_secret"].default),
        dict(database_url=Settings.model_fields["database_url"].default),
    ]:
        with pytest.raises(ValidationError):
            Settings(**(values | invalid))
    monkeypatch.setenv("KUBERNETES_SERVICE_HOST", "10.0.0.1")
    monkeypatch.delenv("APP_ENV", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, cookie_secure=False)


def test_empty_payments_fake_env_is_disabled():
    assert Settings(_env_file=None, payments_fake="").payments_fake is False
    assert Settings(_env_file=None, payments_fake="  ").payments_fake is False


def test_production_has_no_synthetic_catalog_or_seed(client, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(SystemExit, match="disabled"):
        seed()
    templates = client.get(API + "/public/templates").json()
    assert len(templates) == 3 and all(not t["services"] for t in templates)
    admin, _ = owner(template="cleaning")
    assert admin.get(API + "/admin/services").json() == []
    assert admin.post(API + "/admin/business/publish").status_code == 409
