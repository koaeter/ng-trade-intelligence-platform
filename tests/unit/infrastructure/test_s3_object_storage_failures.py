from io import BytesIO

import pytest
from botocore.exceptions import ClientError

from infrastructure.storage.s3 import S3ObjectStorage


class FakeS3Client:
    def __init__(self):
        self.put_calls = []

    def put_object(self, **kwargs):
        self.put_calls.append(kwargs)

    def get_object(self, **_kwargs):
        return {"Body": BytesIO(b"data")}

    def delete_object(self, **_kwargs):
        return None


class FailingInputStream:
    def __init__(self):
        self.reads = 0

    def read(self, _size=-1):
        self.reads += 1
        if self.reads == 1:
            return b"partial object"
        raise OSError("simulated interrupted source stream")


def denied(operation):
    return ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "Access Denied"}},
        operation,
    )


def make_storage(client):
    return S3ObjectStorage(
        bucket="private-test-bucket",
        endpoint_url="https://account.r2.cloudflarestorage.com",
        access_key_id="test-access-key",
        secret_access_key="test-secret-key",
        client=client,
    )


def test_interrupted_input_stream_never_starts_remote_put():
    client = FakeS3Client()
    storage = make_storage(client)

    with pytest.raises(OSError, match="interrupted"):
        storage.put("sources/interrupted.bin", FailingInputStream())

    assert client.put_calls == []


@pytest.mark.parametrize(
    ("operation", "invoke"),
    [
        ("PutObject", lambda storage: storage.put("sources/denied.bin", BytesIO(b"data"))),
        ("GetObject", lambda storage: storage.get("sources/denied.bin")),
        ("DeleteObject", lambda storage: storage.delete("sources/denied.bin")),
    ],
)
def test_s3_access_denied_errors_are_not_suppressed(operation, invoke):
    class AccessDeniedClient(FakeS3Client):
        def put_object(self, **_kwargs):
            raise denied("PutObject")

        def get_object(self, **_kwargs):
            raise denied("GetObject")

        def delete_object(self, **_kwargs):
            raise denied("DeleteObject")

    storage = make_storage(AccessDeniedClient())

    with pytest.raises(ClientError) as error:
        invoke(storage)

    assert error.value.response["Error"]["Code"] == "AccessDenied"
    assert error.value.operation_name == operation


def test_remote_put_failure_is_propagated_without_reporting_stored_object():
    class FailingPutClient(FakeS3Client):
        def put_object(self, **_kwargs):
            raise denied("PutObject")

    storage = make_storage(FailingPutClient())

    with pytest.raises(ClientError):
        storage.put("sources/denied.bin", BytesIO(b"data"))
