import json
import re


def parse_json(text: str):
    """Models sometimes wrap JSON in code fences. Strip them, then parse."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return json.loads(cleaned)
