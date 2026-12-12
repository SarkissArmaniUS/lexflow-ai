import json
import re

from fastapi.testclient import TestClient

import app.privacy.router as privacy
import app.routers.reviews as reviews_router
from app.main import app

client = TestClient(app)
LAW = {"X-Tenant-Id": "demo-law-firm"}
CLINIC = {"X-Tenant-Id": "demo-dental-clinic"}

CONTRACT = b"""1. Services. Contractor develops the mobile application.
2. Payment. Client pays USD 4,000 within 30 days after acceptance.
3. Intellectual Property. Contractor grants Client a license to use the Work Product.
4. Confidentiality. Each party keeps the other party's information confidential during the term.
"""


def upload(headers, data=CONTRACT, name="contract.txt"):
    return client.post("/documents", headers=headers, files={"file": (name, data, "text/plain")}).json()


def test_unknown_tenant_is_rejected():
    r = client.get("/documents", headers={"X-Tenant-Id": "nobody"})
    assert r.status_code == 403


def test_document_of_other_tenant_is_not_visible():
    doc = upload(LAW)
    assert client.patch(f"/documents/{doc['id']}", headers=CLINIC, json={"text": "x"}).status_code == 404
    r = client.post("/reviews", headers=CLINIC, json={"task": "check", "document_ids": [doc["id"]]})
    assert r.status_code == 404


def test_consent_is_required_for_client_requests():
    r = client.post("/requests", headers=LAW, json={
        "client_name": "Demo", "contact": "demo@example.com",
        "request_type": "consultation", "description": "test", "consent_to_processing": False,
    })
    assert r.status_code == 400


def test_local_only_tenant_gets_501_with_reason(monkeypatch):
    monkeypatch.setattr(privacy, "CLOUD_LLM_ENABLED", True)  # isolate the tenant-policy reason
    doc = upload(CLINIC)
    r = client.post("/reviews", headers=CLINIC, json={"task": "check", "document_ids": [doc["id"]]})
    assert r.status_code == 501
    assert "tenant policy is local_only" in r.json()["detail"]
