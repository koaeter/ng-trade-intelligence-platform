from pathlib import Path

import pytest

from infrastructure.storage.config import configured_object_storage
from infrastructure.storage.local import LocalObjectStorage
from infrastructure.storage.s3 import S3ObjectStorage


def test_development_defaults_to_local_storage(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.delenv("TRADE_STORAGE_PROVIDER", raising=False)
    monkeypatch.setenv("TRADE_STORAGE_LOCAL_ROOT", str(tmp_path))

    assert isinstance(configured_object_storage(), LocalObjectStorage)


def test_staging_requires_explicit_storage_provider(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.delenv("TRADE_STORAGE_PROVIDER", raising=False)

    with pytest.raises(RuntimeError, match="explicitly configured"):
        configured_object_storage()


def test_staging_cannot_use_ephemeral_local_storage(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_STORAGE_PROVIDER", "local")

    with pytest.raises(RuntimeError, match="not permitted"):
        configured_object_storage()


def test_r2_requires_all_credentials(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("TRADE_R2_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("TRADE_R2_BUCKET", "private-bucket")
    monkeypatch.delenv("TRADE_R2_ACCESS_KEY_ID", raising=False)
    monkeypatch.delenv("TRADE_R2_SECRET_ACCESS_KEY", raising=False)

    with pytest.raises(RuntimeError, match="R2 requires"):
        configured_object_storage()


def test_r2_rejects_invalid_account_id(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("TRADE_R2_ACCOUNT_ID", "invalid")
    monkeypatch.setenv("TRADE_R2_BUCKET", "private-bucket")
    monkeypatch.setenv("TRADE_R2_ACCESS_KEY_ID", "test-access")
    monkeypatch.setenv("TRADE_R2_SECRET_ACCESS_KEY", "test-secret")

    with pytest.raises(RuntimeError, match="32-character hexadecimal"):
        configured_object_storage()


def test_r2_builds_expected_s3_endpoint(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("TRADE_STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("TRADE_R2_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("TRADE_R2_BUCKET", "private-bucket")
    monkeypatch.setenv("TRADE_R2_ACCESS_KEY_ID", "test-access")
    monkeypatch.setenv("TRADE_R2_SECRET_ACCESS_KEY", "test-secret")

    storage = configured_object_storage()

    assert isinstance(storage, S3ObjectStorage)
    assert storage.bucket == "private-bucket"


def test_missing_app_environment_defaults_to_production_safety(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.delenv("TRADE_STORAGE_PROVIDER", raising=False)

    with pytest.raises(RuntimeError, match="explicitly configured"):
        configured_object_storage()
