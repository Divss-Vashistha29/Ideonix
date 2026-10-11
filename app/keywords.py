import logging
import os
import re
from typing import Any

from app.gemini_client import call_gemini_json

logger = logging.getLogger(__name__)


PROMPT_TEMPLATE = """You are an AI market research specialist for the Indian mobile app ecosystem.
Analyze the following app idea, which may be written in English or Hinglish (Hindi + English).

Extract:
1. Category: A standard app category (e.g. Finance, Retail & Commerce, Health & Fitness, Education, Productivity, Food & Grocery, Logistics).
2. Keywords: 5 to 8 specific search keywords/phrases suitable for finding competing mobile apps on the Google Play Store in India. Include English and common Indian/Hinglish terms where appropriate (e.g., "khata book", "kirana billing", "UPI payment reconciliation").
3. Target Users: 2 to 4 distinct target user segments in India.

App Idea:
"{idea}"

Return ONLY valid JSON matching this schema:
{{
  "category": "string",
  "keywords": ["string", "string", ...],
  "target_users": ["string", "string", ...]
}}
"""


def _fallback_keywords(idea: str) -> dict[str, Any]:
    """Deterministic fallback to extract category, keywords, and target users when LLM is unavailable."""
    lower = idea.lower()

    category = "General"
    keywords: list[str] = []
    target_users: list[str] = ["mobile users in India"]

    if any(k in lower for k in ["upi", "payment", "dukaan", "shop", "khata", "expense", "billing", "kirana", "hisab"]):
        category = "Finance"
        keywords = [
            "small business expense tracking",
            "UPI payment management",
            "merchant bookkeeping",
            "kirana billing khata",
            "daily sales tracker India",
            "digital bahi khata",
        ]
        target_users = ["small shop owners", "kirana merchants", "independent traders"]
    elif any(k in lower for k in ["food", "restaurant", "tiffin", "mess", "delivery", "khana", "snack"]):
        category = "Food & Grocery"
        keywords = [
            "daily tiffin delivery",
            "local mess food ordering",
            "home cooked food delivery India",
            "cloud kitchen meal plan",
            "grocery delivery app",
        ]
        target_users = ["college students", "working professionals", "local home chefs"]
    elif any(k in lower for k in ["doctor", "health", "medicine", "hospital", "dawa", "fitness"]):
        category = "Health & Fitness"
        keywords = [
            "online doctor consultation India",
            "medicine reminder app",
            "local clinic appointment booking",
            "health vitals tracker",
            "generic medicine finder",
        ]
        target_users = ["chronic patients", "seniors", "busy families"]
    elif any(k in lower for k in ["study", "exam", "upsc", "ssc", "padhai", "coaching", "student"]):
        category = "Education"
        keywords = [
            "competitive exam preparation",
            "online mock test series",
            "Hinglish video lectures",
            "daily current affairs quiz",
            "student study planner",
        ]
        target_users = ["aspirants preparing for exams", "college students"]
    else:
        # Generic fallback derived from tokenizing the idea
        words = [w for w in re.findall(r"\b\w+\b", lower) if len(w) > 3][:5]
        base_keyword = " ".join(words) if words else "mobile app India"
        keywords = [
            base_keyword,
            f"{base_keyword} app",
            f"best {base_keyword}",
            f"{base_keyword} India",
            "daily mobile utility India",
        ]
        target_users = ["smartphone users in India", "small business owners"]

    return {
        "category": category,
        "keywords": keywords,
        "target_users": target_users,
        "is_fallback": True,
    }


def idea_to_keywords(idea: str) -> dict[str, Any]:
    """Convert an English or Hinglish app idea into category, search keywords, and target users.

    Uses Gemini API when configured; otherwise falls back gracefully to deterministic keyword extraction.
    """
    cleaned_idea = idea.strip()
    if not cleaned_idea:
        raise ValueError("Idea must not be blank.")

    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        try:
            prompt = PROMPT_TEMPLATE.format(idea=cleaned_idea)
            result = call_gemini_json(prompt)

            # Validate schema
            category = str(result.get("category", "")).strip() or "General"
            raw_keywords = result.get("keywords")
            raw_users = result.get("target_users")

            keywords = [str(k).strip() for k in raw_keywords if str(k).strip()] if isinstance(raw_keywords, list) else []
            target_users = [str(u).strip() for u in raw_users if str(u).strip()] if isinstance(raw_users, list) else []

            if 3 <= len(keywords) <= 12 and target_users:
                return {
                    "category": category,
                    "keywords": keywords[:8],
                    "target_users": target_users,
                }
            logger.warning("LLM returned incomplete keyword structure, falling back to heuristic parser.")
        except Exception as exc:
            logger.warning("Failed to extract keywords via LLM (%s), using heuristic fallback.", exc)

    return _fallback_keywords(cleaned_idea)
