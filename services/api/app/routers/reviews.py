from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.store import audit, documents, new_id, now, reviews
from app.tenants import get_tenant
from lexflow_agents.graph import run_review

router = APIRouter(prefix="/reviews", tags=["contract reviews"])


class ReviewIn(BaseModel):
    task: str
    document_ids: list[str]


class DecisionIn(BaseModel):
    reviewer: str
    decision: str  # approve | reject
    comment: str | None = None


@router.post("")
def create_review(body: ReviewIn, tenant: str = Depends(get_tenant)):
    # Isolation: another tenant's document is treated as non-existent
    for doc_id in body.document_ids:
        doc = documents.get(doc_id)
        if not doc or doc["tenant"] != tenant:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")

    result = run_review(tenant=tenant, task=body.task, document_ids=body.document_ids)
    review_id = new_id("rev")
    reviews[review_id] = {
        "id": review_id,
        "tenant": tenant,
        "task": body.task,
        "document_ids": body.document_ids,
        "plan": result["plan"],
        "findings": result["findings"],
        "status": result["status"],
        "decision": None,
        "created_at": now(),
    }
    audit(tenant, "orchestrator", "review.created", route="local", details={"review_id": review_id, "plan": result["plan"]})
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
    review["decision"] = {"by": body.reviewer, "decision": body.decision, "comment": body.comment, "at": now()}
    review["status"] = "approved" if body.decision == "approve" else "rejected"
    audit(tenant, body.reviewer, f"review.{body.decision}", details={"review_id": review_id})
    return review
