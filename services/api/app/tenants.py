from fastapi import Header, HTTPException

from app.store import TENANTS


def get_tenant(x_tenant_id: str = Header(...)) -> str:
    """The tenant comes from the header and is validated. All data queries are filtered by it."""
    if x_tenant_id not in TENANTS:
        raise HTTPException(status_code=403, detail="Unknown tenant")
    return x_tenant_id
