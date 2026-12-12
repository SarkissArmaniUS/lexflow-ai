from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from app import repo
from app.store import new_id, now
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
    record = {
        "id": req_id,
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
    created = repo.create_request(tenant, record)
    repo.audit(tenant, "client", "request.created", details={"request_id": req_id})
    return created


@router.get("")
def list_requests(tenant: str = Depends(get_tenant)):
    return repo.list_requests(tenant)
