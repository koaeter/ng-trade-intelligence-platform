from fastapi import FastAPI
from fastapi.testclient import TestClient

from apps.api import web


def test_web_router_serves_index_and_static_assets(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<main>Review workspace</main>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('ready');")
    monkeypatch.setattr(web, "WEB_DIST_DIR", tmp_path)

    app = FastAPI()
    app.include_router(web.router)
    client = TestClient(app)

    assert client.get("/").text == "<main>Review workspace</main>"
    assert client.get("/assets/app.js").text == "console.log('ready');"


def test_web_router_falls_back_to_index_for_client_routes(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<main>Review workspace</main>")
    monkeypatch.setattr(web, "WEB_DIST_DIR", tmp_path)

    app = FastAPI()
    app.include_router(web.router)
    response = TestClient(app).get("/documents/doc-1")

    assert response.status_code == 200
    assert response.text == "<main>Review workspace</main>"


def test_web_router_does_not_swallow_unknown_api_paths(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<main>Review workspace</main>")
    monkeypatch.setattr(web, "WEB_DIST_DIR", tmp_path)

    app = FastAPI()
    app.include_router(web.router)
    response = TestClient(app).get("/api/not-a-route")

    assert response.status_code == 404
    assert response.json() == {"detail": "Not found"}
