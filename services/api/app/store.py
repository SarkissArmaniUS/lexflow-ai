"""Tenant policy and small helpers. Data itself lives in PostgreSQL (see app/repo.py)."""
import uuid
from datetime import datetime, timezone

# Tenant policy. Mirrors the tenants table in infrastructure/db/init.sql.
# cloud_allowed: fictional or non-sensitive data only; cloud models may be used.
# local_only: data never leaves the local machine.
TENANTS = {
    "demo-law-firm": {"name": "Demo Law Firm", "policy": "cloud_allowed"},
    "demo-dental-clinic": {"name": "Demo Dental Clinic", "policy": "local_only"},
}


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def latest_version(doc: dict) -> dict:
    return doc["versions"][-1]
