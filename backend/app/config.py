import os
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = Field(
        default_factory=lambda: (
            "production" if os.getenv("KUBERNETES_SERVICE_HOST") else "development"
        )
    )
    database_url: str = "postgresql+psycopg://kezekai:local-only-change-this@localhost:5432/kezekai"
    jwt_secret: str = "replace-with-a-random-local-development-secret"
    access_token_minutes: int = 60
    web_origin: str = "http://localhost:5173"
    cookie_secure: bool = False
    whatsapp_access_token: str = ""
    whatsapp_phone_id: str = ""
    whatsapp_phone_number: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_api_version: str = ""
    whatsapp_template: str = ""
    whatsapp_language: str = "ru"
    whatsapp_reminder_minutes: int = Field(default=1440, gt=0, le=10080)
    telegram_bot_token: str = ""
    telegram_bot_username: str = ""
    telegram_api_base: str = "https://api.telegram.org"
    telegram_reminder_minutes: int = Field(default=1440, gt=0, le=10080)
    password_reset_ttl_minutes: int = Field(default=10, ge=1, le=120)
    password_reset_requests_per_window: int = Field(default=3, ge=1, le=100)
    password_reset_window_minutes: int = Field(default=15, ge=1, le=1440)
    password_reset_max_attempts: int = Field(default=5, ge=1, le=100)
    early_slot_offer_minutes: int = Field(default=30, ge=1, le=1440)
    resend_api_key: str = ""
    resend_from: str = "KezekAI <noreply@kezekai.kz>"
    resend_api_base: str = "https://api.resend.com"
    email_reminder_minutes: int = Field(default=1440, gt=0, le=10080)

    @property
    def telegram_enabled(self) -> bool:
        import re

        return bool(
            re.fullmatch(r"\d+:[A-Za-z0-9_-]{30,}", self.telegram_bot_token)
            and re.fullmatch(r"[A-Za-z0-9_]{5,32}", self.telegram_bot_username)
        )

    @property
    def resend_enabled(self) -> bool:
        return bool(
            self.resend_api_key.strip()
            and "@" in self.resend_from
            and "\n" not in self.resend_from
            and "\r" not in self.resend_from
        )

    @property
    def whatsapp_enabled(self):
        import re

        return bool(
            all(
                (
                    self.whatsapp_access_token,
                    self.whatsapp_app_secret,
                    self.whatsapp_verify_token,
                    self.whatsapp_template,
                )
            )
            and re.fullmatch(r"v[0-9]+\.[0-9]+", self.whatsapp_api_version)
            and self.whatsapp_phone_id.isdigit()
            and re.fullmatch(r"[1-9][0-9]{6,14}", self.whatsapp_phone_number)
        )

    calendar_api_key: str | None = None
    maps_api_key: str | None = None

    # Freedom Pay. Merchant credentials belong to each business and are stored
    # encrypted with this key; an empty key disables payment setup.
    payments_encryption_key: str = ""
    public_api_url: str = ""
    freedompay_base_url: str = "https://api.freedompay.kz"
    freedompay_timeout_seconds: int = Field(default=15, gt=0, le=60)
    payment_hold_minutes: int = Field(default=15, ge=1, le=1440)
    payments_fake: bool = False

    # 2GIS Catalog geocoder for city detection. Empty key disables the call;
    # the browser then falls back to the local GeoNames lookup.
    twogis_api_key: str = ""
    twogis_base_url: str = "https://catalog.api.2gis.com/3.0/items/geocode"
    # 2GIS rejects bare "ru" with 400 "Can not deserialize ru as locale".
    twogis_locale: str = "ru_KZ"
    twogis_timeout_seconds: int = Field(default=8, gt=0, le=30)

    @property
    def payments_ready(self) -> bool:
        return bool(self.payments_encryption_key)

    @property
    def payments_fake_enabled(self) -> bool:
        return self.app_env == "test" and self.payments_fake

    @property
    def callback_base(self) -> str:
        return (self.public_api_url or self.web_origin.rstrip("/") + "/api/v1").rstrip("/")

    @field_validator("payments_fake", mode="before")
    @classmethod
    def empty_boolean_is_false(cls, value):
        """Treat an empty env value as false instead of failing to parse."""
        if isinstance(value, str) and not value.strip():
            return False
        return value

    @model_validator(mode="after")
    def require_production_settings(self):
        if self.app_env == "production":
            origin = urlsplit(self.web_origin)
            if (
                origin.scheme != "https"
                or not origin.hostname
                or origin.path
                or origin.query
                or origin.fragment
                or origin.username
                or origin.password
            ):
                raise ValueError("WEB_ORIGIN must be an HTTPS origin")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production")
            if (
                len(self.jwt_secret.strip()) < 32
                or self.jwt_secret == type(self).model_fields["jwt_secret"].default
            ):
                raise ValueError("Set a unique JWT_SECRET of at least 32 characters")
            if (
                not self.database_url.startswith("postgresql")
                or "local-only-change-this" in self.database_url
            ):
                raise ValueError("Set a production PostgreSQL connection")
            if self.payments_encryption_key:
                import base64
                import binascii

                try:
                    key = base64.urlsafe_b64decode(self.payments_encryption_key)
                except (binascii.Error, ValueError):
                    raise ValueError("PAYMENTS_ENCRYPTION_KEY must be base64") from None
                if len(key) != 32:
                    raise ValueError("PAYMENTS_ENCRYPTION_KEY must decode to 32 bytes")
        return self


settings = Settings()
