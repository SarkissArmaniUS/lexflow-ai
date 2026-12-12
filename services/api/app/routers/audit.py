from fastapi import APIRouter, Depends

from app.store import audit_log
from app.tenants import get_tenant

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def list_audit(tenant: str = Depends(get_tenant)):
    return [e for e in audit_log if e["tenant"] == tenant]
