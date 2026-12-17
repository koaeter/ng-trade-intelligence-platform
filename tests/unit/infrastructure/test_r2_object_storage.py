from hashlib import sha256
from io import BytesIO
from typing import Any

import pytest

from infrastructure.storage.r2 import R2ObjectStorage


class FakeS3Client:
    def __init__(self) -> None:
        self.put_request: dict[str, Any] | None = None
        self.deleted: dict[str, str] | None = None
        self.object_body = BytesIO(b"stored document")

    def put_object(self, **kwargs: Any) -> None:
        self.put_request = kwargs
        assert kwargs["Body"].read() == b"document bytes"

    def get_object(self, **kwargs: Any) -> dict[str, Any]:
        assert kwargs == {"Bucket": "private-bucket", "Key": "sources/doc.pdf"}
        self.object_body.seek(0)
        return {"Body": self.object_body}

    def delete_object(self, **kwargs: Any) -> None:
        self.deleted = kwargs


def test_r2_put_records_content_type_size_and_sha256() -> None:
    client = FakeS3Client()
    storage = R2ObjectStorage(client, "private-bucket")

    stored = storage.put(
        "sources/doc.pdf",
        BytesIO(b"document bytes"),
        "application/pdf",
    )

    assert stored.key == "sources/doc.pdf"
    assert stored.content_type == "application/pdf"
    assert stored.size_bytes == len(b"document bytes")
    assert client.put_request is not None
    assert client.put_request["Bucket"] == "private-bucket"
    assert client.put_request["Key"] == "sources/doc.pdf"
    assert client.put_request["ContentType"] == "application/pdf"
    assert client.put_request["Metadata"]["sha256"] == sha256(b"document bytes").hexdigest()


def test_r2_get_returns_object_stream() -> None:
    storage = R2ObjectStorage(FakeS3Client(), "private-bucket")
    assert storage.get("sources/doc.pdf").read() == b"stored document"


def test_r2_delete_targets_exact_bucket_and_key() -> None:
    client = FakeS3Client()
    storage = R2ObjectStorage(client, "private-bucket")

    storage.delete("sources/doc.pdf")

    assert client.deleted == {"Bucket": "private-bucket", "Key": "sources/doc.pdf"}


@pytest.mark.parametrize(
    "key",
    ["", "/absolute.pdf", "../escape.pdf", "sources/../escape.pdf", "sources//empty.pdf", r"sources\\escape.pdf"],
)
def test_r2_rejects_unsafe_keys_before_request(key: str) -> None:
    client = FakeS3Client()
    storage = R2ObjectStorage(client, "private-bucket")

    with pytest.raises(ValueError, match="traversal-safe"):
        storage.put(key, BytesIO(b"document"))

    assert client.put_request is None
