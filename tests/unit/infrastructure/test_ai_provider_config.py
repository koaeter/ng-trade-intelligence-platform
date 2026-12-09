import pytest

from infrastructure.intelligence.config import configured_provider


def test_provider_configuration_requires_all_secrets(monkeypatch):
    monkeypatch.delenv("TRADE_AI_BASE_URL", raising=False)
    monkeypatch.delenv("TRADE_AI_API_KEY", raising=False)
    monkeypatch.delenv("TRADE_AI_MODEL", raising=False)
    with pytest.raises(RuntimeError, match="must be configured"):
        configured_provider()


def test_provider_configuration_builds_adapter_without_exposing_secret(monkeypatch):
    monkeypatch.setenv("TRADE_AI_BASE_URL", "https://llm.example/v1")
    monkeypatch.setenv("TRADE_AI_API_KEY", "test-secret")
    monkeypatch.setenv("TRADE_AI_MODEL", "test-model")
    monkeypatch.setenv("TRADE_AI_TIMEOUT_SECONDS", "12")
    provider = configured_provider()
    assert provider.model_name == "test-model"
    assert provider.timeout_seconds == 12
    assert provider.api_key == "test-secret"


def test_provider_configuration_rejects_invalid_limits(monkeypatch):
    monkeypatch.setenv("TRADE_AI_BASE_URL", "https://llm.example/v1")
    monkeypatch.setenv("TRADE_AI_API_KEY", "test-secret")
    monkeypatch.setenv("TRADE_AI_MODEL", "test-model")
    monkeypatch.setenv("TRADE_AI_TIMEOUT_SECONDS", "not-a-number")
    with pytest.raises(RuntimeError, match="must be numeric"):
        configured_provider()
