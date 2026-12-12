from fastapi import APIRouter, Depends

from app import repo
from app.tenants import get_tenant

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def list_audit(tenant: str = Depends(get_tenant)):
    return repo.list_audit(tenant)
