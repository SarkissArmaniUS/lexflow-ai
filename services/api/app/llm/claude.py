"""Verification model: Claude via the Messages API. Used only for small, targeted checks."""
import httpx

from app.config import ANTHROPIC_API_KEY, CLAUDE_MODEL


def generate_text(prompt: str) -> str:
    if not ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    response = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": CLAUDE_MODEL,
            "max_tokens": 512,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=25,
    )
    response.raise_for_status()
    return "".join(block["text"] for block in response.json()["content"] if block.get("type") == "text")
