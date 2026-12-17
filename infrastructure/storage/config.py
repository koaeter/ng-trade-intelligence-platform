"""Environment-backed construction of configured object storage."""

from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import urlparse

import boto3
from botocore.config import Config

from infrastructure.storage.local import LocalObjectStorage
from infrastructure.storage.r2 import R2ObjectStorage
from packages.application.source.object_storage import ObjectStorage


def configured_object_storage() -> ObjectStorage:
    """Build local development storage or a private Cloudflare R2 adapter.

    Staging and production must explicitly select R2; they never silently fall
    back to ephemeral container storage.
    """
    app_env = os.getenv("APP_ENV", "development").strip().casefold()
    provider = os.getenv("TRADE_STORAGE_PROVIDER", "").strip().casefold()

    if not provider:
        if app_env in {"development", "dev", "test"}:
            provider = "local"
        else:
            raise RuntimeError(
                "TRADE_STORAGE_PROVIDER must be explicitly configured outside development"
            )

    if provider == "local":
        if app_env not in {"development", "dev", "test"}:
            raise RuntimeError("Local object storage is not permitted outside development")
        root = Path(os.getenv("TRADE_STORAGE_LOCAL_ROOT", ".data/objects"))
        return LocalObjectStorage(root)

    if provider != "r2":
        raise RuntimeError("TRADE_STORAGE_PROVIDER must be 'local' or 'r2'")

    account_id = os.getenv("TRADE_R2_ACCOUNT_ID", "").strip()
    bucket = os.getenv("TRADE_R2_BUCKET", "").strip()
    access_key_id = os.getenv("TRADE_R2_ACCESS_KEY_ID", "").strip()
    secret_access_key = os.getenv("TRADE_R2_SECRET_ACCESS_KEY", "")

    if not all((account_id, bucket, access_key_id, secret_access_key)):
        raise RuntimeError(
            "R2 requires TRADE_R2_ACCOUNT_ID, TRADE_R2_BUCKET, "
            "TRADE_R2_ACCESS_KEY_ID, and TRADE_R2_SECRET_ACCESS_KEY"
        )
    if not re.fullmatch(r"[0-9a-fA-F]{32}", account_id):
        raise RuntimeError("TRADE_R2_ACCOUNT_ID must be a 32-character hexadecimal ID")

    endpoint = f"https://{account_id}.r2.cloudflarestorage.com"
    if urlparse(endpoint).scheme != "https":
        raise RuntimeError("R2 endpoint must use HTTPS")

    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name="auto",
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        config=Config(signature_version="s3v4", retries={"max_attempts": 3}),
    )
    return R2ObjectStorage(client=client, bucket=bucket)
