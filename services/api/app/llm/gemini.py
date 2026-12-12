"""Analysis model: Gemini via REST, with the same model fallback idea as DocParseAI."""
import httpx

from app.config import GEMINI_API_KEY, GEMINI_MODELS

BUSY_STATUSES = {429, 500, 502, 503, 504}


class LLMUnavailable(Exception):
    """Temporary failure: overload, rate limit or timeout on every model."""


def generate_json(prompt: str) -> str:
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set")
    last_error: Exception | None = None
    for model in GEMINI_MODELS:
        try:
            response = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
                },
                timeout=25,
            )
        except httpx.TimeoutException as e:
            last_error = e
            continue
        if response.status_code in BUSY_STATUSES:
            last_error = LLMUnavailable(f"{model}: HTTP {response.status_code}")
            continue
        response.raise_for_status()  # bad key or bad request: switching models will not help
        return response.json()["candidates"][0]["content"]["parts"][0]["text"]
    raise LLMUnavailable(str(last_error))
