"""Tests for single-server mode: /api prefix handling and serving the web app."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main as main_module


def test_health_works_with_and_without_api_prefix(client: TestClient) -> None:
    for path in ("/health", "/api/health"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert response.json()["status"] == "ok"


def test_api_prefix_keeps_auth_and_json_404(client: TestClient) -> None:
    response = client.get("/api/me")
    assert response.status_code == 401
    assert "detail" in response.json()

    response = client.post(
        "/api/auth/login",
        json={"nickname": "nobody", "pin": "1234"},
    )
    assert response.status_code == 401

    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_root_serves_index_when_build_is_missing(client: TestClient, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(main_module, "FRONTEND_DIST", tmp_path / "no-dist")
    response = client.get("/")
    assert response.status_code == 404
    assert "Frontend build not found" in response.json()["detail"]


def test_fake_dist_is_served_with_spa_fallback(
    tmp_path: Path, monkeypatch
) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>MindCare test shell</html>", encoding="utf-8")
    (dist / "manifest.webmanifest").write_text("{}", encoding="utf-8")
    secret = tmp_path / "secret.txt"
    secret.write_text("do not serve", encoding="utf-8")

    monkeypatch.setattr(main_module, "FRONTEND_DIST", dist)

    # Build a small app with the same routes and middleware as the real app.
    test_app = FastAPI()

    @test_app.middleware("http")
    async def accept_api_prefix(request, call_next):
        path = request.scope["path"]
        request.scope["mindcare_original_path"] = path
        if path == "/api" or path.startswith("/api/"):
            request.scope["path"] = path[4:] or "/"
        return await call_next(request)

    @test_app.get("/ping")
    def ping() -> dict:
        return {"ok": True}

    test_app.add_api_route(
        "/{full_path:path}",
        main_module.serve_frontend,
        methods=["GET"],
        include_in_schema=False,
    )

    with TestClient(test_app) as local_client:
        assert local_client.get("/api/ping").json() == {"ok": True}
        assert local_client.get("/api/missing").status_code == 404
        index = local_client.get("/")
        assert index.status_code == 200
        assert "MindCare test shell" in index.text
        deep = local_client.get("/journal/new")
        assert deep.status_code == 200
        assert "MindCare test shell" in deep.text
        manifest = local_client.get("/manifest.webmanifest")
        assert manifest.status_code == 200
        assert manifest.text == "{}"
        # Files outside dist are never served.
        outside = local_client.get("/../secret.txt")
        assert "do not serve" not in outside.text


def test_real_app_accepts_api_prefixed_registration(client: TestClient, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(main_module, "FRONTEND_DIST", tmp_path / "no-dist")
    response = client.post(
        "/api/auth/register",
        json={"nickname": "single1", "pin": "1234", "language": "en", "goals": []},
    )
    assert response.status_code == 201, response.text
    assert "access_token" in response.json()
