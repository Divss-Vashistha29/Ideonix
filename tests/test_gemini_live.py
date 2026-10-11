import os

import pytest

from app.gemini_client import call_gemini


pytestmark = pytest.mark.skipif(
    not os.getenv("GEMINI_API_KEY"),
    reason="Set GEMINI_API_KEY in the environment or .env for a live API test.",
)


def test_real_gemini_connectivity() -> None:
    response = call_gemini("Reply with exactly: Ideonix Gemini connection successful")

    assert isinstance(response, str)
    assert response.strip()
