from io import BytesIO

import pytest

from infrastructure.storage.s3 import S3ObjectStorage


class FakeBody(BytesIO):
    pass


class FakeS3Client:
    def __init__(self):
        self.objects = {}
        self.put_calls = []

    def put_object(self, **kwargs):
        self.put_calls.append(kwargs)
        self.objects[(kwargs["Bucket"], kwargs["Key"])] = kwargs["Body"]
        return {"ETag": '"test"'}

    def get_object(self, **kwargs):
        return {"Body": FakeBody(self.objects[(kwargs["Bucket"], kwargs["Key"])])}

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


def test_s3_storage_round_trip_and_content_type():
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
    assert storage.get(stored.key).read() == b"regulatory document"


def test_s3_storage_omits_unspecified_content_type():
    storage, client = make_storage()

    storage.put("source/document.bin", BytesIO(b"data"))

    assert "ContentType" not in client.put_calls[0]


@pytest.mark.parametrize(
    "key",
    ["", "/absolute/object", "../escape", "folder/../escape", "folder\\escape", "bad\x00key"],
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


def test_s3_storage_requires_https_endpoint():
    with pytest.raises(ValueError, match="HTTPS"):
        S3ObjectStorage(
            bucket="private-test-bucket",
            endpoint_url="http://storage.example.test",
            access_key_id="test",
            secret_access_key="test",
            client=FakeS3Client(),
        )
