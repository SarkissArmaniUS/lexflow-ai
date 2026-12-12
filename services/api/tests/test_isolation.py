from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
LAW = {"X-Tenant-Id": "demo-law-firm"}
CLINIC = {"X-Tenant-Id": "demo-dental-clinic"}


def test_unknown_tenant_is_rejected():
    r = client.get("/documents", headers={"X-Tenant-Id": "nobody"})
    assert r.status_code == 403


def test_document_of_other_tenant_is_not_visible():
    r = client.post("/documents", headers=LAW, files={"file": ("nda.pdf", b"%PDF-demo", "application/pdf")})
    doc_id = r.json()["id"]

    r = client.patch(f"/documents/{doc_id}", headers=CLINIC, json={"text": "x"})
    assert r.status_code == 404

    r = client.post("/reviews", headers=CLINIC, json={"task": "check", "document_ids": [doc_id]})
    assert r.status_code == 404


def test_consent_is_required_for_client_requests():
    r = client.post("/requests", headers=LAW, json={
        "client_name": "Demo", "contact": "demo@example.com",
        "request_type": "consultation", "description": "test", "consent_to_processing": False,
    })
    assert r.status_code == 400


def test_review_waits_for_human_approval():
    doc = client.post("/documents", headers=LAW, files={"file": ("a.pdf", b"x", "application/pdf")}).json()
    review = client.post("/reviews", headers=LAW, json={"task": "audit", "document_ids": [doc["id"]]}).json()
    assert review["status"] == "awaiting_human_approval"
    decided = client.post(f"/reviews/{review['id']}/decision", headers=LAW,
                          json={"reviewer": "lawyer@demo", "decision": "approve"}).json()
    assert decided["status"] == "approved"
