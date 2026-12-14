import pytest
from pydantic import ValidationError

from infrastructure.database.config import DatabaseSettings


def test_development_can_reuse_application_database_for_audit(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("TRADE_SECURITY_AUDIT_DATABASE_URL", raising=False)

    settings = DatabaseSettings(_env_file=None)

    assert settings.app_env == "development"
    assert settings.security_audit_database_url is None


@pytest.mark.parametrize("environment", ["production", "prod"])
def test_production_requires_a_dedicated_security_audit_database(
    monkeypatch, environment
):
    monkeypatch.setenv("APP_ENV", environment)
    monkeypatch.delenv("TRADE_SECURITY_AUDIT_DATABASE_URL", raising=False)

    with pytest.raises(
        ValidationError,
        match="TRADE_SECURITY_AUDIT_DATABASE_URL is required",
    ):
        DatabaseSettings(_env_file=None)


def test_production_accepts_dedicated_security_audit_database_url(monkeypatch):
    audit_database_url = (
        "postgresql+psycopg://trade_audit_writer:secret@localhost:5432/trade_intelligence"
    )
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("TRADE_SECURITY_AUDIT_DATABASE_URL", audit_database_url)

    settings = DatabaseSettings(_env_file=None)

    assert settings.security_audit_database_url == audit_database_url


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "postgresql://trade:secret@db.example:5432/trade",
            "postgresql+psycopg://trade:secret@db.example:5432/trade",
        ),
        (
            "postgres://trade:secret@db.example:5432/trade",
            "postgresql+psycopg://trade:secret@db.example:5432/trade",
        ),
        (
            "postgresql+psycopg://trade:secret@localhost:5432/trade",
            "postgresql+psycopg://trade:secret@localhost:5432/trade",
        ),
    ],
)
def test_database_url_normalizes_managed_postgres_schemes(
    monkeypatch, url, expected
):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_DATABASE_URL", url)

    settings = DatabaseSettings(_env_file=None)

    assert settings.database_url == expected
