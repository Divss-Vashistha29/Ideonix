"""Category analytics for Exact, Strong and Partial matches.

For each category that has apps, this produces:
- overall sentiment across the category's reviews
- feature-wise sentiment: which features are praised or criticised, and how often
- strengths, weaknesses and common complaint themes
- coverage of each proposed idea feature, and the market gaps

Each match must carry 'feature_keywords' and 'reviews' (each review with 'content' and 'sentiment').
"""
from collections import Counter
from typing import Any, Dict, List, Sequence

from backend.nlp import config
from backend.nlp.feature_matching import (
    PARTIAL,
    SUPPORTED,
    evidence_level,
    link_reviews_to_features,
    match_idea_features,
    sentiment_lean,
)
from backend.nlp.sentiment import summarize
from backend.nlp.text_utils import content_terms, normalize_term

MAX_FEATURES = 12

COMPLAINT_THEMES = {
    "Crashes & bugs": ("crash", "bug", "error", "freeze", "hang", "glitch"),
    "Ads & pop-ups": ("ads", "advertisement", "popup"),
    "Slow performance": ("slow", "lag", "laggy", "loading", "stuck"),
    "Login / OTP problems": ("login", "otp", "password", "verification"),
    "Price / subscription": ("price", "paid", "subscription", "premium", "refund", "charge"),
    "Data loss / sync": ("sync", "backup", "lost", "delete"),
    "Missing features": ("missing", "option", "wish"),
}
THEME_TERMS = {
    theme: frozenset(normalize_term(word) for word in words)
    for theme, words in COMPLAINT_THEMES.items()
}


def _category_block(category: str, apps: List[Dict[str, Any]], idea_features: Sequence[str]) -> Dict[str, Any]:
    pooled: List[Dict[str, Any]] = []
    feature_counter: Counter = Counter()
    app_rows: List[Dict[str, Any]] = []

    for app in apps:
        reviews = app.get("reviews", [])
        pooled.extend({**review, "app_id": app.get("app_id")} for review in reviews)
        feature_counter.update(set(app.get("feature_keywords", [])))
        app_rows.append({
            "app_id": app.get("app_id"),
            "title": app.get("title"),
            "description_relevance": app.get("description_relevance"),
            "feature_keywords": app.get("feature_keywords", []),
            "total_reviews": len(reviews),
        })

    # Feature-wise sentiment across the whole category
    labels = [label for label, _ in feature_counter.most_common(MAX_FEATURES)]
    linked = link_reviews_to_features(pooled, labels)
    feature_rows: List[Dict[str, Any]] = []
    for label in labels:
        stats = linked[label]
        feature_rows.append({
            "feature": label,
            "apps_with_feature": feature_counter[label],
            "mentions": stats["mentions"],
            "positive": stats["Positive"],
            "negative": stats["Negative"],
            "neutral": stats["Neutral"],
            "sentiment_lean": sentiment_lean(stats["Positive"], stats["Negative"]),
            "evidence": evidence_level(stats["mentions"]),
            "examples": stats["examples"],
        })
    feature_rows.sort(key=lambda row: row["mentions"], reverse=True)
    strengths = [row["feature"] for row in feature_rows if row["sentiment_lean"] == "Positive majority"][:5]
    weaknesses = [row["feature"] for row in feature_rows if row["sentiment_lean"] == "Negative majority"][:5]

    # Complaint themes from negative reviews only
    theme_counts: Counter = Counter()
    for review in pooled:
        if review.get("sentiment") != "Negative":
            continue
        terms = set(content_terms(review.get("content") or ""))
        for theme, theme_terms in THEME_TERMS.items():
            if terms & theme_terms:
                theme_counts[theme] += 1
    themes = [{"theme": theme, "negative_reviews": count} for theme, count in theme_counts.most_common()]
    feature_complaints = [
        {"feature": row["feature"], "negative_mentions": row["negative"], "examples": row["examples"]["Negative"]}
        for row in sorted(feature_rows, key=lambda row: row["negative"], reverse=True)
        if row["negative"] > 0
    ][:5]

    # Coverage of the user's proposed features, and gaps
    coverage: List[Dict[str, Any]] = []
    for idea_feature in idea_features:
        supporting: List[str] = []
        partial = 0
        for app in apps:
            status = match_idea_features([idea_feature], app.get("feature_keywords", []))[0]["status"]
            if status == SUPPORTED:
                supporting.append(app.get("title") or str(app.get("app_id")))
            elif status == PARTIAL:
                partial += 1
        mentions = link_reviews_to_features(pooled, [idea_feature])[idea_feature]["mentions"]

        if not supporting and not partial:
            if mentions >= config.FEATURE_MIN_MENTIONS:
                status_text = "Mentioned in reviews, but no matched app lists it"
            else:
                status_text = "Possible gap: not evidenced in store data or reviews; verify manually"
        elif len(supporting) >= len(apps) / 2:
            status_text = "Common in this category"
        else:
            status_text = "Limited coverage in this category"

        coverage.append({
            "idea_feature": idea_feature,
            "covered_apps": len(supporting),
            "partial_apps": partial,
            "review_mentions": mentions,
            "status": status_text,
        })
    market_gaps = [row["idea_feature"] for row in coverage if row["covered_apps"] + row["partial_apps"] == 0]

    notes: List[str] = []
    if not pooled:
        notes.append("No usable reviews were available for this category.")
    elif len(pooled) < len(apps) * config.REVIEWS_PER_APP * 0.5:
        notes.append(
            f"Only {len(pooled)} usable reviews across {len(apps)} app(s); treat percentages as indicative."
        )

    return {
        "category": category,
        "app_count": len(apps),
        "apps": app_rows,
        "total_reviews": len(pooled),
        "overall_sentiment": summarize(pooled),
        "feature_analytics": feature_rows,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "common_complaints": {
            "themes": themes[:6],
            "feature_complaints": feature_complaints,
        },
        "idea_feature_coverage": coverage,
        "market_gaps": market_gaps,
        "notes": notes,
    }


def analyze_categories(matches: Sequence[Dict[str, Any]], idea_features: Sequence[str]) -> Dict[str, Dict[str, Any]]:
    """Blocks only for categories that have apps. Empty categories are not included."""
    result: Dict[str, Dict[str, Any]] = {}
    for category in config.CATEGORY_ORDER:
        group = [app for app in matches if app.get("category") == category]
        if group:
            result[category] = _category_block(category, group, list(idea_features or []))
    return result
