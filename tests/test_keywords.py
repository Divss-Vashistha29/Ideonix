import pytest
from app import keywords


def test_idea_to_keywords_rejects_blank():
    with pytest.raises(ValueError, match="blank"):
        keywords.idea_to_keywords("   ")


def test_idea_to_keywords_fallback_english_finance(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = keywords.idea_to_keywords("An app helping small Indian shops manage UPI payments and daily expenses")

    assert res["category"] == "Finance"
    assert len(res["keywords"]) >= 5
    assert len(res["target_users"]) >= 1
    assert any("upi" in k.lower() or "expense" in k.lower() for k in res["keywords"])


def test_idea_to_keywords_fallback_hinglish(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    # Hinglish idea for food delivery
    res = keywords.idea_to_keywords("Ghar ka khana aur daily tiffin delivery mess college students ke liye")

    assert res["category"] == "Food & Grocery"
    assert len(res["keywords"]) >= 5
    assert any("tiffin" in k.lower() or "food" in k.lower() for k in res["keywords"])
    assert any("student" in u.lower() for u in res["target_users"])


def test_idea_to_keywords_with_mocked_llm(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key")

    def mock_call_gemini_json(prompt: str):
        return {
            "category": "Logistics",
            "keywords": [
                "local delivery app",
                "hyperlocal delivery India",
                "kirana store logistics",
                "bike courier delivery",
                "same day parcel",
            ],
            "target_users": ["kirana stores", "local retailers", "courier drivers"],
        }

    monkeypatch.setattr(keywords, "call_gemini_json", mock_call_gemini_json)

    res = keywords.idea_to_keywords("A bike courier delivery service for kirana parcels")
    assert res["category"] == "Logistics"
    assert len(res["keywords"]) == 5
    assert "kirana stores" in res["target_users"]
    assert res.get("is_fallback") is None
