from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    database_url: str = "postgresql+psycopg://trade:trade@localhost:5432/trade_intelligence"
    security_audit_database_url: str | None = None
    model_config = SettingsConfigDict(env_prefix="TRADE_", env_file=".env", extra="ignore")


settings = DatabaseSettings()
