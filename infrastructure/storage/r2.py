"""Cloudflare R2 object storage adapter using its S3-compatible API."""

from __future__ import annotations

import hashlib
from tempfile import SpooledTemporaryFile
from typing import Any, BinaryIO, cast

from packages.application.source.object_storage import StoredObject


class R2ObjectStorage:
    """Private-bucket object storage backed by Cloudflare R2."""

    def __init__(self, client: Any, bucket: str) -> None:
        if not bucket.strip():
            raise ValueError("R2 bucket name must not be empty")
        self.client = client
        self.bucket = bucket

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

    def put(
        self,
        key: str,
        content: BinaryIO,
        content_type: str | None = None,
    ) -> StoredObject:
        self._validate_key(key)
        digest = hashlib.sha256()
        size = 0

        # Spool large objects to disk instead of holding an entire document in RAM.
        with SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as body:
            while chunk := content.read(1024 * 1024):
                if not isinstance(chunk, bytes):
                    raise TypeError("Object storage content stream must return bytes")
                body.write(chunk)
                digest.update(chunk)
                size += len(chunk)
            body.seek(0)

            request: dict[str, Any] = {
                "Bucket": self.bucket,
                "Key": key,
                "Body": body,
                "ContentLength": size,
                "Metadata": {"sha256": digest.hexdigest()},
            }
            if content_type:
                request["ContentType"] = content_type
            self.client.put_object(**request)

        return StoredObject(key=key, content_type=content_type, size_bytes=size)

    def get(self, key: str) -> BinaryIO:
        self._validate_key(key)
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return cast(BinaryIO, response["Body"])

    def delete(self, key: str) -> None:
        self._validate_key(key)
        self.client.delete_object(Bucket=self.bucket, Key=key)
