import base64

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from infrastructure.security.staging_access import install_staging_access


def create_client(username: str | None = "reviewer", password: str | None = "test-secret"):
    app = FastAPI()
    install_staging_access(app, username=username, password=password)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/")
    def index():
        return {"page": "review"}

    @app.get("/api/v1/documents")
    def documents():
        return [{"id": "doc-1"}]

    return TestClient(app)


def test_staging_health_probe_is_public():
    response = create_client().get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/", "/api/v1/documents"])
def test_staging_pages_and_api_require_credentials(path):
    response = create_client().get(path)

    assert response.status_code == 401
    assert response.headers["www-authenticate"].startswith("Basic ")
    assert response.headers["cache-control"] == "no-store"


def test_staging_accepts_correct_credentials():
    token = base64.b64encode(b"reviewer:test-secret").decode("ascii")

    response = create_client().get(
        "/api/v1/documents",
        headers={"Authorization": f"Basic {token}"},
    )

    assert response.status_code == 200
    assert response.json() == [{"id": "doc-1"}]


def test_staging_rejects_wrong_password():
    token = base64.b64encode(b"reviewer:wrong-secret").decode("ascii")

    response = create_client().get(
        "/",
        headers={"Authorization": f"Basic {token}"},
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("username", "password"),
    [(None, "secret"), ("reviewer", None), ("", "secret"), ("reviewer", "")],
)
def test_staging_refuses_missing_credentials(username, password):
    with pytest.raises(RuntimeError, match="STAGING_BASIC_AUTH"):
        create_client(username, password)


def test_staging_username_cannot_contain_basic_auth_separator():
    with pytest.raises(RuntimeError, match="must not contain"):
        create_client("reviewer:other", "secret")
