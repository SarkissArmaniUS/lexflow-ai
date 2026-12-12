"""A review paused for the lawyer is stored in PostgreSQL and survives an API restart."""
import pytest
from fastapi.testclient import TestClient

from app.checkpoints import reset_checkpointer
from app.main import app

client = TestClient(app)
LAW = {"X-Tenant-Id": "demo-law-firm"}
CONTRACT = b"1. Services. Contractor develops the application.\n2. Payment. Client pays USD 4,000.\n"


@pytest.fixture
def cloud(monkeypatch):
    import app.privacy.router as privacy
    import app.routers.reviews as reviews_router
    import json
    monkeypatch.setattr(privacy, "CLOUD_LLM_ENABLED", True)
    monkeypatch.setattr(reviews_router, "generate_json", lambda prompt: json.dumps({"findings": []}))


def test_paused_review_is_resumed_after_restart(cloud):
    doc = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()
    review = client.post("/reviews", headers=LAW, json={"task": "check", "document_ids": [doc["id"]]}).json()
    assert review["status"] == "awaiting_human_approval"

    reset_checkpointer()  # the old connection and saver are gone, as after a restart

    decided = client.post(f"/reviews/{review['id']}/decision", headers=LAW,
                          json={"reviewer": "lawyer@demo", "decision": "approve"})
    assert decided.status_code == 200
    assert decided.json()["status"] == "approved"


def test_state_is_in_the_database_not_in_memory(cloud):
    import psycopg
    from app.config import DATABASE_URL
    doc = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()
    review = client.post("/reviews", headers=LAW, json={"task": "check", "document_ids": [doc["id"]]}).json()
    with psycopg.connect(DATABASE_URL) as conn:
        (count,) = conn.execute("SELECT count(*) FROM checkpoints WHERE thread_id = %s",
                                (review["id"],)).fetchone()
    assert count > 0
