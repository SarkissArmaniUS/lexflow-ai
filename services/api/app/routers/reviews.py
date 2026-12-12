import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.config import ANTHROPIC_API_KEY
from app.llm.claude import generate_text
from app.llm.gemini import LLMUnavailable, generate_json
from app.privacy.router import choose_route
from app.store import audit, documents, latest_version, new_id, now, reviews
from app.tenants import get_tenant
from lexflow_agents.graph import resume_review, run_review

router = APIRouter(prefix="/reviews", tags=["contract reviews"])


class ReviewIn(BaseModel):
    task: str
    document_ids: list[str]
    second_check: bool = False  # optional Claude check; uses Anthropic credits


class DecisionIn(BaseModel):
    reviewer: str
    decision: str  # approve | reject
    comment: str | None = None


@router.post("")
def create_review(body: ReviewIn, tenant: str = Depends(get_tenant)):
    docs = []
    for doc_id in body.document_ids:
        doc = documents.get(doc_id)
        # Isolation: another tenant's document is treated as non-existent
        if not doc or doc["tenant"] != tenant:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        clauses = latest_version(doc)["clauses"]
        if not clauses:
            raise HTTPException(status_code=400, detail=f"Document {doc_id} has no numbered clauses")
        docs.append({"id": doc_id, "title": doc["title"], "clauses": clauses})

    route, reason = choose_route(tenant, "\n".join(c["text"] for d in docs for c in d["clauses"]))
    if route == "local":
        raise HTTPException(
            status_code=501,
            detail=f"Local model is not connected yet (last step). Refused because: {reason}.",
        )

    if body.second_check and not ANTHROPIC_API_KEY:
        raise HTTPException(status_code=400, detail="Second check needs ANTHROPIC_API_KEY in .env")
    verify = generate_text if body.second_check else None

    review_id = new_id("rev")  # also the LangGraph thread id, so the paused graph can be resumed
    try:
        result = run_review(task=body.task, documents=docs, analyze=generate_json, verify=verify,
                            thread_id=review_id)
    except LLMUnavailable as e:
        raise HTTPException(status_code=503, detail=f"Model temporarily unavailable: {e}")
    except RuntimeError as e:  # missing API key
        raise HTTPException(status_code=503, detail=str(e))
    except httpx.HTTPError as e:  # provider rejected the request (bad key, bad input)
        raise HTTPException(status_code=502, detail=f"Model provider error: {e}")
    except ValueError as e:  # model returned something that is not valid JSON
        raise HTTPException(status_code=502, detail=f"Model returned invalid JSON: {e}")

    reviews[review_id] = {
        "id": review_id,
        "tenant": tenant,
        "task": body.task,
        "document_ids": body.document_ids,
        "route": route,
        "models": {"analysis": "gemini", "verification": "claude" if body.second_check else "none"},
        "plan": result["plan"],
        "findings": result["findings"],
        "rejected": result["rejected"],
        "status": result["status"],
        "decision": None,
        "created_at": now(),
    }
    audit(tenant, "orchestrator", "review.created", route=route,
          details={"review_id": review_id, "findings": len(result["findings"]), "rejected": len(result["rejected"])})
    return reviews[review_id]


@router.get("")
def list_reviews(tenant: str = Depends(get_tenant)):
    return [r for r in reviews.values() if r["tenant"] == tenant]


@router.post("/{review_id}/decision")
def decide(review_id: str, body: DecisionIn, tenant: str = Depends(get_tenant)):
    review = reviews.get(review_id)
    if not review or review["tenant"] != tenant:
        raise HTTPException(status_code=404, detail="Review not found")
    if review["status"] != "awaiting_human_approval":
        raise HTTPException(status_code=409, detail="Review is not waiting for approval")
    if body.decision not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="decision must be approve or reject")
    decision = {"by": body.reviewer, "decision": body.decision, "comment": body.comment, "at": now()}
    result = resume_review(review_id, decision)  # continues the graph paused at human_review
    review["decision"] = decision
    review["status"] = result["status"]
    audit(tenant, body.reviewer, f"review.{body.decision}", details={"review_id": review_id})
    return review
