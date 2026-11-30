from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    app_env: str = Field(
        default="development",
        validation_alias=AliasChoices("APP_ENV", "TRADE_APP_ENV"),
    )
    database_url: str = "postgresql+psycopg://trade:trade@localhost:5432/trade_intelligence"
    security_audit_database_url: str | None = None

    model_config = SettingsConfigDict(env_prefix="TRADE_", env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def require_dedicated_audit_database_in_production(self) -> "DatabaseSettings":
        if (
            self.app_env.strip().casefold() in {"prod", "production"}
            and not self.security_audit_database_url
        ):
            raise ValueError(
                "TRADE_SECURITY_AUDIT_DATABASE_URL is required when APP_ENV=production"
            )
        return self


settings = DatabaseSettings()
