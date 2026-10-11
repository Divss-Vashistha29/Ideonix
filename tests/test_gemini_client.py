from types import SimpleNamespace

import pytest

from app import gemini_client


def test_call_gemini_uses_configured_model_and_returns_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    class FakeInteractions:
        def create(self, *, model: str, input: str) -> SimpleNamespace:
            captured["model"] = model
            captured["input"] = input
            return SimpleNamespace(output_text=" Gemini says hello ")

    class FakeClient:
        def __init__(self, *, api_key: str, http_options: object) -> None:
            captured["api_key"] = api_key
            captured["http_options"] = http_options
            self.interactions = FakeInteractions()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setattr(gemini_client.genai, "Client", FakeClient)

    result = gemini_client.call_gemini("Say hello")

    assert result == "Gemini says hello"
    assert captured["api_key"] == "test-key"
    assert captured["model"] == "test-model"
    assert captured["input"] == "Say hello"


def test_call_gemini_requires_api_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        gemini_client.call_gemini("Say hello")


def test_call_gemini_rejects_blank_prompt() -> None:
    with pytest.raises(ValueError, match="Prompt"):
        gemini_client.call_gemini("   ")


def test_call_gemini_retries_on_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    attempts = 0

    class FakeInteractions:
        def create(self, *, model: str, input: str) -> SimpleNamespace:
            nonlocal attempts
            attempts += 1
            if attempts < 2:
                raise RuntimeError("429 Resource has been exhausted (rate limit)")
            return SimpleNamespace(output_text="Success after retry")

    class FakeClient:
        def __init__(self, *, api_key: str, http_options: object) -> None:
            self.interactions = FakeInteractions()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini_client.genai, "Client", FakeClient)
    monkeypatch.setattr(gemini_client, "INITIAL_BACKOFF_SECONDS", 0.001)

    result = gemini_client.call_gemini("Test retry", retries=3)
    assert result == "Success after retry"
    assert attempts == 2


def test_call_gemini_json_parses_clean_json(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeInteractions:
        def create(self, *, model: str, input: str) -> SimpleNamespace:
            return SimpleNamespace(output_text='```json\n{"category": "Finance", "keywords": ["upi"]}\n```')

    class FakeClient:
        def __init__(self, *, api_key: str, http_options: object) -> None:
            self.interactions = FakeInteractions()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini_client.genai, "Client", FakeClient)

    parsed = gemini_client.call_gemini_json("Extract keywords")
    assert parsed == {"category": "Finance", "keywords": ["upi"]}


def test_call_gemini_json_raises_on_invalid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeInteractions:
        def create(self, *, model: str, input: str) -> SimpleNamespace:
            return SimpleNamespace(output_text="Not valid json at all")

    class FakeClient:
        def __init__(self, *, api_key: str, http_options: object) -> None:
            self.interactions = FakeInteractions()

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(gemini_client.genai, "Client", FakeClient)

    with pytest.raises(ValueError, match="Failed to parse JSON"):
        gemini_client.call_gemini_json("Extract keywords")

