from decimal import Decimal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Saari settings .env file se aati hain."""

    database_url: str
    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    discount_threshold: Decimal = Decimal("10000")
    discount_percent: Decimal = Decimal("5")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
