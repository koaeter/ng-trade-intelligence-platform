"""S3-compatible object storage adapter (including Cloudflare R2)."""

from __future__ import annotations

import hashlib
from tempfile import SpooledTemporaryFile
from typing import Any, BinaryIO, cast
from urllib.parse import urlparse

from botocore.config import Config  # type: ignore[import-untyped]

from packages.application.source.object_storage import StoredObject


class S3ObjectStorage:
    """Private S3-compatible object storage adapter (including Cloudflare R2)."""

    def __init__(
        self,
        *,
        bucket: str,
        endpoint_url: str,
        access_key_id: str,
        secret_access_key: str,
        region_name: str = "auto",
        client: Any | None = None,
    ) -> None:
        if not bucket.strip():
            raise ValueError("An object-storage bucket is required")
        endpoint = urlparse(endpoint_url)
        if endpoint.scheme != "https" or not endpoint.hostname:
            raise ValueError("Object-storage endpoint must use HTTPS")
        self.bucket = bucket
        self.client = (
            client
            if client is not None
            else self._create_client(
                endpoint_url=endpoint_url,
                access_key_id=access_key_id,
                secret_access_key=secret_access_key,
                region_name=region_name,
            )
        )

    @staticmethod
    def _create_client(
        *,
        endpoint_url: str,
        access_key_id: str,
        secret_access_key: str,
        region_name: str,
    ) -> Any:
        import boto3  # type: ignore[import-untyped]

        return boto3.client(
            "s3",
            endpoint_url=endpoint_url,
            region_name=region_name,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
            ),
        )

    @staticmethod
    def _validate_key(key: str) -> None:
        parts = key.split("/")
        if (
            not key
            or key.startswith("/")
            or "\\" in key
            or any(part in {"", ".", ".."} for part in parts)
            or any(ord(character) < 32 or ord(character) == 127 for character in key)
        ):
            raise ValueError("Storage key must be relative and traversal-safe")

    def put(self, key: str, content: BinaryIO, content_type: str | None = None) -> StoredObject:
        self._validate_key(key)
        digest = hashlib.sha256()
        size = 0

        # Keep memory bounded for large source documents.
        with SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as body:
            while chunk := content.read(1024 * 1024):
                if not isinstance(chunk, bytes):
                    raise TypeError("Object storage content stream must return bytes")
                body.write(chunk)
                digest.update(chunk)
                size += len(chunk)
            body.seek(0)

            arguments: dict[str, Any] = {
                "Bucket": self.bucket,
                "Key": key,
                "Body": body,
                "ContentLength": size,
                "Metadata": {"sha256": digest.hexdigest()},
            }
            if content_type:
                arguments["ContentType"] = content_type
            self.client.put_object(**arguments)

        return StoredObject(key=key, content_type=content_type, size_bytes=size)

    def get(self, key: str) -> BinaryIO:
        self._validate_key(key)
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        body = response["Body"]
        if isinstance(body, bytes):
            from io import BytesIO

            return BytesIO(body)
        return cast(BinaryIO, body)

    def delete(self, key: str) -> None:
        self._validate_key(key)
        self.client.delete_object(Bucket=self.bucket, Key=key)
