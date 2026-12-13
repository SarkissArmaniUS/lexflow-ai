"""Research step: the cited article must exist in the official text. Fake text, no network."""
import json
import uuid

import lexflow_agents.sources as sources
from lexflow_agents.graph import run_review

DOC = [{"id": "doc_1", "title": "c.txt", "clauses": [
    {"ref": "1", "page": 1, "text": "Processor. Contractor processes personal data on Client's instructions."}]}]

GDPR_TEXT = ("Intro text.\nArticle 28\nProcessor\nWhere processing is to be carried out on behalf of a "
             "controller, the controller shall use only processors providing sufficient guarantees.\n")


def analyze_citing(source_id: str, article: str):
    def analyze(prompt: str) -> str:
        return json.dumps({"findings": [{
            "title": "Missing processor terms", "severity": "high", "document_id": "doc_1", "clause_ref": "1",
            "quote": "Contractor processes personal data", "conflict_with": None,
            "legal_basis": {"source_id": source_id, "article": article},
            "explanation": "Processing on behalf of a controller needs processor terms."}]})
    return analyze


def fake_gdpr(text: str):
    def load(source_id: str) -> dict:
        return {"id": source_id, "title": "GDPR", "url": "https://example.test/gdpr",
                "checked_at": "2026-12-12T00:00:00+00:00", "text": text}
    return load


def review(analyze):
    return run_review("data processing review", DOC, analyze, thread_id=str(uuid.uuid4()))


def test_cited_article_is_found_with_check_date(monkeypatch):
    monkeypatch.setattr(sources, "load_source", fake_gdpr(GDPR_TEXT))
    finding = review(analyze_citing("gdpr-eu-2016-679", "28"))["findings"][0]
    assert finding["research"]["status"] == "found"
    assert finding["research"]["excerpt"].startswith("Processor")
    assert finding["research"]["checked_at"] == "2026-12-12T00:00:00+00:00"


def test_missing_article_is_flagged(monkeypatch):
    monkeypatch.setattr(sources, "load_source", fake_gdpr(GDPR_TEXT))
    finding = review(analyze_citing("gdpr-eu-2016-679", "99"))["findings"][0]
    assert finding["research"]["status"] == "not_found"
    assert finding["research"]["excerpt"] is None


def test_unavailable_source_does_not_stop_the_review(monkeypatch):
    def offline(source_id):
        raise OSError("network unreachable")
    monkeypatch.setattr(sources, "load_source", offline)
    out = review(analyze_citing("gdpr-eu-2016-679", "28"))
    assert out["findings"][0]["research"]["status"] == "source_unavailable"
    assert out["status"] == "awaiting_human_approval"


def test_unknown_source_id_is_not_fetched(monkeypatch):
    called = []
    monkeypatch.setattr(sources, "load_source", lambda sid: called.append(sid))
    finding = review(analyze_citing("made-up-source", "1"))["findings"][0]
    assert finding["research"]["status"] == "unknown_source"
    assert called == []


def test_find_article_returns_excerpt_only_for_the_heading():
    source = {"id": "gdpr-eu-2016-679", "text": GDPR_TEXT}
    assert sources.find_article(source, "28").startswith("Processor")
    assert sources.find_article(source, "2") is None  # "Article 2" must not match "Article 28"


US_TEXT = ("Table of contents\n 201  Ownership of copyright .......... 201\n\n"
           "§ 201 · Ownership of copyright1\n(a) Initial Ownership. Copyright in a work vests in the author.\n"
           "Notes\n1. In 1978, section 201(e) was amended by deleting the words.\n"
           "§201(e), Title 17 was amended in a later act.\n")


def test_us_heading_is_found_when_the_model_writes_title_and_section(monkeypatch):
    monkeypatch.setattr(sources, "load_source", fake_gdpr(US_TEXT))
    finding = review(analyze_citing("us-copyright-act", "17 U.S.C. 201"))["findings"][0]
    assert finding["research"]["status"] == "found"
    assert "Ownership of copyright" in finding["research"]["excerpt"]


def test_us_footnote_mention_is_not_taken_as_the_article(monkeypatch):
    text = "Notes\n§201(e), Title 17 was amended in a later act.\n"
    monkeypatch.setattr(sources, "load_source", fake_gdpr(text))
    finding = review(analyze_citing("us-copyright-act", "17 U.S.C. 201"))["findings"][0]
    assert finding["research"]["status"] == "not_found"


def test_article_number_is_normalized():
    assert sources.normalize_article("Article 28") == "28"
    assert sources.normalize_article("17 U.S.C. 201") == "201"
    assert sources.normalize_article("28(1)(b)") == "28"
