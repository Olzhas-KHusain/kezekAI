from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://kezekai:local-only-change-this@localhost:5432/kezekai"
    jwt_secret: str = "replace-with-a-random-local-development-secret"
    access_token_minutes: int = 60
    web_origin: str = "http://localhost:5173"
    cookie_secure: bool = False
    telegram_bot_token: str | None = None
    telegram_business_slug: str | None = None
    telegram_chat_id: str | None = None
    ai_provider_api_key: str | None = None
    calendar_api_key: str | None = None
    maps_api_key: str | None = None


settings = Settings()
