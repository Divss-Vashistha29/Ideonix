import json
import logging
import os
import re
import time
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-3.8-flash"
DEFAULT_TIMEOUT_MS = 30_000

MAX_RETRIES = 3
INITIAL_BACKOFF_SECONDS = 0.5


def clean_json_text(text: str) -> str:
    """Extract and clean raw JSON content from markdown code fences or plain text."""
    trimmed = text.strip()
    fence_pattern = r"^```(?:json)?\s*([\s\S]*?)\s*```$"
    match = re.match(fence_pattern, trimmed, re.IGNORECASE)
    if match:
        trimmed = match.group(1).strip()
    return trimmed


def call_gemini(prompt: str, retries: int = MAX_RETRIES) -> str:
    """Send a text prompt through Google's Gemini API with bounded retries and exponential backoff."""
    if not prompt or not prompt.strip():
        raise ValueError("Prompt must not be blank.")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=DEFAULT_TIMEOUT_MS),
    )

    last_error: Exception | None = None
    delay = INITIAL_BACKOFF_SECONDS

    for attempt in range(1, retries + 1):
        try:
            if hasattr(client, "interactions") and hasattr(client.interactions, "create"):
                response = client.interactions.create(model=model, input=prompt)
                output = getattr(response, "output_text", None)
            else:
                response = client.models.generate_content(model=model, contents=prompt)
                output = getattr(response, "text", None)

            if not isinstance(output, str) or not output.strip():
                raise RuntimeError("Gemini returned an empty or invalid text response.")
            return output.strip()

        except Exception as exc:
            last_error = exc
            error_str = str(exc).lower()

            is_retryable = any(
                code in error_str
                for code in ["429", "rate limit", "quota", "resource_exhausted", "503", "timeout", "unavailable"]
            )
            if attempt < retries and is_retryable:
                logger.warning(
                    "Gemini API attempt %d failed with retryable error: %s. Retrying in %.1fs...",
                    attempt,
                    exc,
                    delay,
                )
                time.sleep(delay)
                delay *= 2
            else:
                break

    raise RuntimeError(f"Gemini API call failed after {attempt} attempt(s): {last_error}") from last_error


def call_gemini_json(prompt: str, retries: int = MAX_RETRIES) -> dict[str, Any]:
    """Call Gemini and parse structured JSON from the response."""
    raw_response = call_gemini(prompt, retries=retries)
    cleaned = clean_json_text(raw_response)

    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            return data
        raise ValueError(f"Expected JSON object, got {type(data).__name__}")
    except json.JSONDecodeError as exc:
        raise ValueError(f"Failed to parse JSON from Gemini response: {exc}. Response text: {raw_response[:200]}") from exc

