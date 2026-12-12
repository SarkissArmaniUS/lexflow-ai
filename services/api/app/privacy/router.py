"""Request routing: local model or cloud.

The decision is made by tenant policy first. Regular expressions are a second line of
defense and can only move a request from cloud to local. When in doubt, route locally.
"""
import re

from app.config import CLOUD_LLM_ENABLED
from app.store import TENANTS

PII_PATTERNS = [
    r"[\w.+-]+@[\w-]+\.[\w.]+",            # email
    r"\+?\d[\d\s()-]{8,}\d",               # phone
    r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b",   # IBAN
    r"\b\d{10}\b",                         # tax ID
]


def choose_route(tenant: str, text: str) -> tuple[str, str]:
    """Returns (route, reason). The reason is shown to the user when a request is refused."""
    policy = TENANTS[tenant]["policy"]
    if not CLOUD_LLM_ENABLED:
        return "local", "cloud models are disabled (set CLOUD_LLM_ENABLED=true in .env)"
    if policy != "cloud_allowed":
        return "local", f"tenant policy is {policy}"
    if any(re.search(p, text) for p in PII_PATTERNS):
        return "local", "content looks like personal data"
    return "cloud", "tenant allows cloud models and no personal data was detected"


def ask_local(messages: list[dict]) -> str:
    # Ollama connection is the last step. Stub for now.
    raise NotImplementedError("Local LLM (Ollama) is not connected yet")
