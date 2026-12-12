import json
import re

import pytest
from fastapi.testclient import TestClient

import app.privacy.router as privacy
import app.routers.reviews as reviews_router
from app.main import app
from app.ingest.parse import split_clauses

client = TestClient(app)
LAW = {"X-Tenant-Id": "demo-law-firm"}

CONTRACT = b"""1. Services. Contractor develops the mobile application.
2. Payment. Client pays USD 4,000 within 30 days after acceptance.
3. Intellectual Property. Contractor grants Client a license to use the Work Product.
4. Confidentiality. Each party keeps the other party's information confidential during the term.
"""


def fake_analyze(prompt: str) -> str:
    doc_id = re.search(r"document_id=(doc_[0-9a-f]+)", prompt).group(1)
    return json.dumps({"findings": [
        {"title": "IP ownership unclear", "severity": "high", "document_id": doc_id, "clause_ref": "3",
         "quote": "grants Client a license to use the Work Product", "explanation": "License only, no assignment"},
        {"title": "Invented payment term", "severity": "high", "document_id": doc_id, "clause_ref": "2",
         "quote": "Client pays USD 9,999 in advance", "explanation": "Not in the document"},
    ]})


def fake_verify(prompt: str) -> str:
    return json.dumps({"supported": True, "reason": "clause supports the finding"})


@pytest.fixture
def cloud_enabled(monkeypatch):
    monkeypatch.setattr(privacy, "CLOUD_LLM_ENABLED", True)
    monkeypatch.setattr(reviews_router, "generate_json", fake_analyze)
    monkeypatch.setattr(reviews_router, "generate_text", fake_verify)
    monkeypatch.setattr(reviews_router, "ANTHROPIC_API_KEY", "test-key")


def test_split_clauses_keeps_numbers_and_wrapped_lines():
    clauses = split_clauses(["1. Services. First line\ncontinues here.\n2. Payment. Net 30."])
    assert clauses[0]["ref"] == "1"
    assert clauses[0]["text"] == "Services. First line continues here."
    assert clauses[1]["ref"] == "2"


def test_upload_parses_clauses():
    r = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")})
    assert r.status_code == 200
    assert [c["ref"] for c in r.json()["versions"][-1]["clauses"]] == ["1", "2", "3", "4"]


def test_review_keeps_only_quotes_found_in_the_document(cloud_enabled):
    doc = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()
    r = client.post("/reviews", headers=LAW, json={"task": "IP review", "document_ids": [doc["id"]]})
    assert r.status_code == 200
    review = r.json()
    assert [f["title"] for f in review["findings"]] == ["IP ownership unclear"]
    assert review["findings"][0]["verification"] == "quote_matched"
    assert review["findings"][0]["second_model"] == "not_run"  # default: Gemini only
    assert review["models"]["verification"] == "none"
    assert [f["title"] for f in review["rejected"]] == ["Invented payment term"]
    assert review["status"] == "awaiting_human_approval"


def test_second_check_with_claude_is_optional(cloud_enabled):
    doc = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()
    r = client.post("/reviews", headers=LAW,
                    json={"task": "IP review", "document_ids": [doc["id"]], "second_check": True})
    assert r.status_code == 200
    review = r.json()
    assert review["findings"][0]["second_model"] == "supported"
    assert review["models"]["verification"] == "claude"


def test_second_check_without_key_is_refused(cloud_enabled, monkeypatch):
    monkeypatch.setattr(reviews_router, "ANTHROPIC_API_KEY", "")
    doc = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()
    r = client.post("/reviews", headers=LAW,
                    json={"task": "IP review", "document_ids": [doc["id"]], "second_check": True})
    assert r.status_code == 400


def test_lawyer_decision_finalizes_review(cloud_enabled):
    doc = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()
    review = client.post("/reviews", headers=LAW, json={"task": "IP review", "document_ids": [doc["id"]]}).json()
    decided = client.post(f"/reviews/{review['id']}/decision", headers=LAW,
                          json={"reviewer": "lawyer@demo", "decision": "approve"}).json()
    assert decided["status"] == "approved"


def test_real_pdf_yields_numbered_clauses():
    from pathlib import Path
    from app.ingest.parse import extract_pages

    data = (Path(__file__).parent / "fixtures" / "contractor-agreement-demo.pdf").read_bytes()
    clauses = split_clauses(extract_pages("contractor-agreement-demo.pdf", data))
    assert [c["ref"] for c in clauses] == ["1", "2", "3", "4", "5", "6", "7"]
    assert "license to use the Work Product" in clauses[2]["text"]


NDA = b"""1. Confidential Information. Information shared under this NDA stays confidential.
2. Term. Obligations last three years after termination.
"""


def test_cross_document_conflict_quote_is_verified(cloud_enabled, monkeypatch):
    contract_id = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()["id"]
    nda_id = client.post("/documents", headers=LAW, files={"file": ("n.txt", NDA, "text/plain")}).json()["id"]

    def conflict_analyze(prompt: str) -> str:
        return json.dumps({"findings": [
            {"title": "No IP ownership in NDA", "severity": "medium", "document_id": contract_id, "clause_ref": "3",
             "quote": "grants Client a license to use the Work Product",
             "conflict_with": {"document_id": nda_id, "clause_ref": "1", "quote": "stays confidential"},
             "explanation": "Licence in one document, NDA silent on ownership"},
            {"title": "Invented conflict", "severity": "medium", "document_id": contract_id, "clause_ref": "3",
             "quote": "grants Client a license to use the Work Product",
             "conflict_with": {"document_id": nda_id, "clause_ref": "1", "quote": "assigns all rights"},
             "explanation": "Quote does not exist in the NDA"},
        ]})

    monkeypatch.setattr(reviews_router, "generate_json", conflict_analyze)
    r = client.post("/reviews", headers=LAW, json={"task": "cross-document IP check",
                                                   "document_ids": [contract_id, nda_id]})
    assert r.status_code == 200
    review = r.json()
    assert [f["title"] for f in review["findings"]] == ["No IP ownership in NDA"]
    assert [f["title"] for f in review["rejected"]] == ["Invented conflict"]


def test_lawyer_rejection_resumes_the_paused_graph(cloud_enabled):
    doc = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()
    review = client.post("/reviews", headers=LAW, json={"task": "IP review", "document_ids": [doc["id"]]}).json()
    assert review["status"] == "awaiting_human_approval"
    decided = client.post(f"/reviews/{review['id']}/decision", headers=LAW,
                          json={"reviewer": "lawyer@demo", "decision": "reject", "comment": "Wrong clause"}).json()
    assert decided["status"] == "rejected"
    assert decided["decision"]["comment"] == "Wrong clause"


def test_second_decision_is_refused(cloud_enabled):
    doc = client.post("/documents", headers=LAW, files={"file": ("c.txt", CONTRACT, "text/plain")}).json()
    review = client.post("/reviews", headers=LAW, json={"task": "IP review", "document_ids": [doc["id"]]}).json()
    url = f"/reviews/{review['id']}/decision"
    assert client.post(url, headers=LAW, json={"reviewer": "a", "decision": "approve"}).status_code == 200
    assert client.post(url, headers=LAW, json={"reviewer": "b", "decision": "reject"}).status_code == 409
