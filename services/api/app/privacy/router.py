"""Request routing: local model or cloud.

The decision is made by tenant policy, not by content.
Regular expressions are a second line of defense. When in doubt, route locally (fail closed).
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


def choose_route(tenant: str, text: str, public_source: bool = False) -> str:
    policy = TENANTS[tenant]["policy"]
    if not CLOUD_LLM_ENABLED or policy != "cloud_allowed" or not public_source:
        return "local"
    if any(re.search(p, text) for p in PII_PATTERNS):
        return "local"
    return "cloud"


def ask_local(messages: list[dict]) -> str:
    # Ollama connection is the last step. Stub for now.
    raise NotImplementedError("Local LLM (Ollama) is not connected yet")
