import os

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()


def call_gemini(prompt: str) -> str:
    """Send a text prompt through Google's Gemini Interactions API."""
    if not prompt.strip():
        raise ValueError("Prompt must not be blank.")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=30_000),
    )
    response = client.interactions.create(model=model, input=prompt)
    output = response.output_text
    if not isinstance(output, str) or not output.strip():
        raise RuntimeError("Gemini returned an empty or invalid text response.")
    return output.strip()
