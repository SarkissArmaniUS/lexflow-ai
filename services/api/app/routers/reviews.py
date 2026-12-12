import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import repo
from app.checkpoints import get_checkpointer
from app.config import ANTHROPIC_API_KEY
from app.llm.claude import generate_text
from app.llm.gemini import LLMUnavailable, generate_json
from app.privacy.router import choose_route
from app.store import latest_version, new_id, now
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
        doc = repo.get_document(tenant, doc_id)  # RLS: another tenant's document is simply not found
        if not doc:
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
                            thread_id=review_id, checkpointer=get_checkpointer())
    except LLMUnavailable as e:
        raise HTTPException(status_code=503, detail=f"Model temporarily unavailable: {e}")
    except RuntimeError as e:  # missing API key
        raise HTTPException(status_code=503, detail=str(e))
    except httpx.HTTPError as e:  # provider rejected the request (bad key, bad input)
        raise HTTPException(status_code=502, detail=f"Model provider error: {e}")
    except ValueError as e:  # model returned something that is not valid JSON
        raise HTTPException(status_code=502, detail=f"Model returned invalid JSON: {e}")

    repo.create_review(tenant, {
        "id": review_id,
        "task": body.task,
        "document_ids": body.document_ids,
        "route": route,
        "models": {"analysis": "gemini", "verification": "claude" if body.second_check else "none"},
        "plan": result["plan"],
        "findings": result["findings"],
        "rejected": result["rejected"],
        "status": result["status"],
        "decision": None,
    })
    repo.audit(tenant, "orchestrator", "review.created", route=route,
               details={"review_id": review_id, "findings": len(result["findings"]),
                        "rejected": len(result["rejected"])})
    return repo.get_review(tenant, review_id)


@router.get("")
def list_reviews(tenant: str = Depends(get_tenant)):
    return repo.list_reviews(tenant)


@router.post("/{review_id}/decision")
def decide(review_id: str, body: DecisionIn, tenant: str = Depends(get_tenant)):
    review = repo.get_review(tenant, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    if review["status"] != "awaiting_human_approval":
        raise HTTPException(status_code=409, detail="Review is not waiting for approval")
    if body.decision not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="decision must be approve or reject")
    decision = {"by": body.reviewer, "decision": body.decision, "comment": body.comment, "at": now()}
    try:
        result = resume_review(review_id, decision, checkpointer=get_checkpointer())  # resumes the paused graph
    except LookupError:
        raise HTTPException(
            status_code=409,
            detail="The paused review was lost when the API restarted. Run the review again.",
        )
    repo.update_review(tenant, review_id, status=result["status"], decision=decision)
    repo.audit(tenant, body.reviewer, f"review.{body.decision}", details={"review_id": review_id})
    return repo.get_review(tenant, review_id)
