"""Temporary in-memory storage. Will be replaced by Postgres repositories with RLS."""
import itertools
from datetime import datetime, timezone

# Tenant policy.
# cloud_allowed: fictional or non-sensitive data only; cloud models may be used.
# local_only: data never leaves the local machine.
TENANTS = {
    "demo-law-firm": {"name": "Demo Law Firm", "policy": "cloud_allowed"},
    "demo-dental-clinic": {"name": "Demo Dental Clinic", "policy": "local_only"},
}

_counter = itertools.count(1)

documents: dict[str, dict] = {}
client_requests: dict[str, dict] = {}
reviews: dict[str, dict] = {}
audit_log: list[dict] = []


def new_id(prefix: str) -> str:
    return f"{prefix}_{next(_counter)}"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def latest_version(doc: dict) -> dict:
    return doc["versions"][-1]


def audit(tenant: str, actor: str, action: str, route: str | None = None, details: dict | None = None) -> None:
    audit_log.append({
        "id": new_id("aud"),
        "tenant": tenant,
        "actor": actor,
        "action": action,
        "route": route,
        "details": details or {},
        "at": now(),
    })
