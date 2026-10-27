"""Optional Gemini access.

Every caller must handle None, which means "use the rule-based fallback".
"""
import json
import os
import re
from typing import Any, Optional

from backend.nlp import config

_client = None


def is_enabled() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def _get_client():
    global _client
    if _client is None:
        from google import genai  # lazy import: the project runs without the package
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def generate_text(prompt: str) -> Optional[str]:
    if not is_enabled():
        return None
    try:
        response = _get_client().models.generate_content(
            model=config.GEMINI_MODEL,
            contents=prompt,
        )
        text = (getattr(response, "text", None) or "").strip()
        return text or None
    except Exception as error:  # quota, network, bad key, missing package
        print(f"[llm] Gemini call failed, using fallback: {type(error).__name__}: {error}")
        return None


def generate_json(prompt: str) -> Optional[Any]:
    raw = generate_text(
        prompt + "\n\nReturn ONLY valid JSON. No markdown, no code fences, no commentary."
    )
    if raw is None:
        return None
    cleaned = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw)
    candidates = [cleaned]
    block = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
    if block:
        candidates.append(block.group(1))
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    print("[llm] Could not parse Gemini JSON, using fallback")
    return None
