"""The API reports a clear error when PostgreSQL is not running."""
from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app

client = TestClient(app)


def test_health_is_ok_with_database():
    assert client.get("/health").json() == {"status": "ok"}


def test_health_reports_database_down(monkeypatch):
    monkeypatch.setattr(main_module, "DATABASE_URL", "postgresql://x:y@localhost:1/none")
    r = client.get("/health")
    assert r.status_code == 503
    assert "docker compose" in r.json()["detail"]


def test_request_reports_database_down(monkeypatch):
    import app.db as db
    monkeypatch.setattr(db, "DATABASE_URL", "postgresql://x:y@localhost:1/none")
    r = client.get("/documents", headers={"X-Tenant-Id": "demo-law-firm"})
    assert r.status_code == 503
    assert "docker compose" in r.json()["detail"]
