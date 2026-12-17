from pathlib import Path

import pytest

from infrastructure.storage.config import configured_object_storage
from infrastructure.storage.local import LocalObjectStorage


def test_development_defaults_to_local_storage(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("TRADE_STORAGE_PROVIDER", raising=False)
    monkeypatch.setenv("TRADE_STORAGE_LOCAL_ROOT", str(tmp_path))

    storage = configured_object_storage()

    assert isinstance(storage, LocalObjectStorage)


def test_staging_requires_explicit_storage_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.delenv("TRADE_STORAGE_PROVIDER", raising=False)

    with pytest.raises(RuntimeError, match="explicitly configured"):
        configured_object_storage()


def test_staging_cannot_use_ephemeral_local_storage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_STORAGE_PROVIDER", "local")

    with pytest.raises(RuntimeError, match="not permitted"):
        configured_object_storage()


def test_r2_requires_all_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("TRADE_R2_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("TRADE_R2_BUCKET", "private-bucket")
    monkeypatch.delenv("TRADE_R2_ACCESS_KEY_ID", raising=False)
    monkeypatch.delenv("TRADE_R2_SECRET_ACCESS_KEY", raising=False)

    with pytest.raises(RuntimeError, match="R2 requires"):
        configured_object_storage()


def test_r2_rejects_invalid_account_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("TRADE_R2_ACCOUNT_ID", "not-an-account-id")
    monkeypatch.setenv("TRADE_R2_BUCKET", "private-bucket")
    monkeypatch.setenv("TRADE_R2_ACCESS_KEY_ID", "access")
    monkeypatch.setenv("TRADE_R2_SECRET_ACCESS_KEY", "secret")

    with pytest.raises(RuntimeError, match="32-character hexadecimal"):
        configured_object_storage()


def test_r2_builds_client_for_account_endpoint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from infrastructure.storage import config
    from infrastructure.storage.r2 import R2ObjectStorage

    captured: dict[str, object] = {}

    def fake_client(service_name: str, **kwargs: object) -> object:
        captured["service_name"] = service_name
        captured.update(kwargs)
        return object()

    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("TRADE_R2_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("TRADE_R2_BUCKET", "private-bucket")
    monkeypatch.setenv("TRADE_R2_ACCESS_KEY_ID", "test-access")
    monkeypatch.setenv("TRADE_R2_SECRET_ACCESS_KEY", "test-secret")
    monkeypatch.setattr(config.boto3, "client", fake_client)

    storage = configured_object_storage()

    assert isinstance(storage, R2ObjectStorage)
    assert storage.bucket == "private-bucket"
    assert captured["service_name"] == "s3"
    assert captured["endpoint_url"] == f"https://{'a' * 32}.r2.cloudflarestorage.com"
    assert captured["region_name"] == "auto"
    assert captured["aws_access_key_id"] == "test-access"
