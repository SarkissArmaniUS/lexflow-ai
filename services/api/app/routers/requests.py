from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app.store import audit, client_requests, new_id, now
from app.tenants import get_tenant

router = APIRouter(prefix="/requests", tags=["client requests"])


class ClientRequestIn(BaseModel):
    client_name: str
    contact: str
    request_type: str
    description: str
    consent_to_processing: bool


@router.post("")
def create_request(body: ClientRequestIn, request: Request, tenant: str = Depends(get_tenant)):
    if not body.consent_to_processing:
        raise HTTPException(status_code=400, detail="Consent to data processing is required")
    req_id = new_id("req")
    client_requests[req_id] = {
        "id": req_id,
        "tenant": tenant,
        "client_name": body.client_name,
        "contact": body.contact,
        "request_type": body.request_type,
        "description": body.description,
        "status": "new",
        "consent": {
            "given": True,
            "given_at": now(),
            "ip": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent"),
        },
    }
    audit(tenant, "client", "request.created", details={"request_id": req_id})
    return client_requests[req_id]


@router.get("")
def list_requests(tenant: str = Depends(get_tenant)):
    return [r for r in client_requests.values() if r["tenant"] == tenant]
