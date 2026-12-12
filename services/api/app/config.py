import os
from pathlib import Path

from dotenv import load_dotenv

# Backend reads the root .env (copy .env.example to .env at the project root)
load_dotenv(Path(__file__).resolve().parents[3] / ".env")

CLOUD_LLM_ENABLED = os.getenv("CLOUD_LLM_ENABLED", "false").lower() == "true"
LOCAL_LLM_URL = os.getenv("LOCAL_LLM_URL", "http://localhost:11434")
LOCAL_LLM_MODEL = os.getenv("LOCAL_LLM_MODEL", "qwen2.5:14b")

# Analysis model: Gemini (free tier, same approach as DocParseAI)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODELS = [m.strip() for m in os.getenv(
    "GEMINI_MODELS", "gemini-flash-latest,gemini-flash-lite-latest").split(",") if m.strip()]

# Verification model: Claude (small, cheap calls, independent from the analysis model)
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")
