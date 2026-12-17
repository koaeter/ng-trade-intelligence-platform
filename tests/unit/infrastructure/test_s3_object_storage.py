from hashlib import sha256
from io import BytesIO

import pytest

from infrastructure.storage.s3 import S3ObjectStorage


class FakeS3Client:
    def __init__(self):
        self.objects = {}
        self.put_calls = []

    def put_object(self, **kwargs):
        data = kwargs["Body"].read()
        self.put_calls.append({**kwargs, "Body": data})
        self.objects[(kwargs["Bucket"], kwargs["Key"])] = data
        return {"ETag": '"test"'}

    def get_object(self, **kwargs):
        return {"Body": BytesIO(self.objects[(kwargs["Bucket"], kwargs["Key"])])}

    def delete_object(self, **kwargs):
        self.objects.pop((kwargs["Bucket"], kwargs["Key"]), None)


def make_storage():
    client = FakeS3Client()
    storage = S3ObjectStorage(
        bucket="private-test-bucket",
        endpoint_url="https://account.r2.cloudflarestorage.com",
        access_key_id="test-access-key",
        secret_access_key="test-secret-key",
        client=client,
    )
    return storage, client


def test_s3_storage_round_trip_content_type_and_sha256():
    storage, client = make_storage()

    stored = storage.put(
        "sources/nafdac/document.pdf",
        BytesIO(b"regulatory document"),
        "application/pdf",
    )

    assert stored.key == "sources/nafdac/document.pdf"
    assert stored.content_type == "application/pdf"
    assert stored.size_bytes == len(b"regulatory document")
    assert client.put_calls[0]["ContentType"] == "application/pdf"
    assert client.put_calls[0]["ContentLength"] == len(b"regulatory document")
    assert client.put_calls[0]["Metadata"]["sha256"] == sha256(
        b"regulatory document"
    ).hexdigest()
    assert storage.get(stored.key).read() == b"regulatory document"


def test_s3_storage_omits_unspecified_content_type():
    storage, client = make_storage()

    storage.put("source/document.bin", BytesIO(b"data"))

    assert "ContentType" not in client.put_calls[0]


@pytest.mark.parametrize(
    "key",
    [
        "",
        "/absolute/object",
        "../escape",
        "folder/../escape",
        "folder//object",
        r"folder\\object",
        "bad" + chr(0) + "key",
    ],
)
def test_s3_storage_rejects_unsafe_keys(key):
    storage, _ = make_storage()

    with pytest.raises(ValueError):
        storage.put(key, BytesIO(b"data"))


def test_s3_storage_delete():
    storage, client = make_storage()
    storage.put("source/document.pdf", BytesIO(b"document"))

    storage.delete("source/document.pdf")

    assert ("private-test-bucket", "source/document.pdf") not in client.objects


@pytest.mark.parametrize("endpoint", ["http://storage.example.test", "https://"])
def test_s3_storage_requires_valid_https_endpoint(endpoint):
    with pytest.raises(ValueError, match="HTTPS"):
        S3ObjectStorage(
            bucket="private-test-bucket",
            endpoint_url=endpoint,
            access_key_id="test",
            secret_access_key="test",
            client=FakeS3Client(),
        )
