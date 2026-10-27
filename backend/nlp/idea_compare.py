"""Competitor enrichment: AI (or rule-based) summary and feature keywords from store text.

Rules
- The summary must not copy the store description (an 8-word overlap check rejects copies).
- Feature keywords are short labels such as "Expense Tracking", never raw sentences.
- Gemini feature labels are kept only when the store description supports them.
"""
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Sequence

from backend.nlp import config, llm_client
from backend.nlp.description_matching import classify_apps
from backend.nlp.text_utils import clean_text, content_terms, normalize_term

# (trigger words, feature label). Triggers are matched after stemming and concept mapping.
FEATURE_LEXICON = (
    (("expense", "expenses", "spending", "kharch"), "Expense Tracking"),
    (("budget", "budgets", "bajat"), "Budget Planning"),
    (("alert", "alerts", "notification", "notifications"), "Alerts & Notifications"),
    (("reminder", "reminders", "remind"), "Reminders"),
    (("report", "reports", "analytics", "insight", "insights", "statistic", "statistics",
      "chart", "charts"), "Reports & Analytics"),
    (("schedule", "scheduling", "calendar", "timetable"), "Scheduling"),
    (("offline",), "Offline Access"),
    (("share", "sharing", "export"), "Sharing & Export"),
    (("chat", "message", "messages", "messaging"), "Chat & Messaging"),
    (("payment", "payments", "upi", "wallet"), "Payments"),
    (("booking", "book", "reserve", "reservation"), "Booking"),
    (("quiz", "quizzes", "practice", "mock"), "Quizzes & Practice"),
    (("lesson", "lessons", "course", "courses", "video", "videos"), "Lessons & Content"),
    (("habit", "habits", "streak", "streaks"), "Habit Tracking"),
    (("goal", "goals", "target", "targets"), "Goal Setting"),
    (("scan", "scanner", "scanning", "ocr"), "Scanning"),
    (("search", "filter", "filters"), "Search & Filters"),
    (("backup", "sync", "cloud"), "Cloud Sync & Backup"),
    (("language", "languages", "multilingual", "bhasha"), "Multilingual Support"),
    (("personalize", "personalise", "personalized", "personalised",
      "recommendation", "recommendations"), "Personalization"),
    (("workout", "exercise", "fitness"), "Fitness Tracking"),
    (("meal", "meals", "calorie", "calories", "diet", "nutrition"), "Nutrition Tracking"),
    (("invoice", "invoices", "billing", "bill", "bills"), "Invoicing & Bills"),
    (("location", "gps", "map", "maps", "navigation"), "Maps & Location"),
    (("order", "orders", "delivery", "cart"), "Orders & Delivery"),
    (("security", "secure", "password", "lock", "biometric"), "Security & Lock"),
    (("note", "notes", "journal", "diary"), "Notes & Journal"),
    (("task", "tasks", "todo", "checklist"), "Task Management"),
    (("login", "signin", "otp"), "Login & OTP"),
)

_TERM_TO_FEATURE: Dict[str, str] = {}
for _triggers, _label in FEATURE_LEXICON:
    for _word in _triggers:
        _TERM_TO_FEATURE.setdefault(normalize_term(_word), _label)


def lexicon_features(text: str, limit: int = 8) -> List[str]:
    """Feature labels in the order they first appear in the text."""
    found: List[str] = []
    for term in content_terms(text):
        label = _TERM_TO_FEATURE.get(term)
        if label and label not in found:
            found.append(label)
            if len(found) >= limit:
                break
    return found


def _copies_source(summary: str, description: str, window: int = 8) -> bool:
    source = re.findall(r"\w+", description.lower())
    output = re.findall(r"\w+", summary.lower())
    if len(source) < window or len(output) < window:
        return False
    grams = {tuple(source[i:i + window]) for i in range(len(source) - window + 1)}
    return any(tuple(output[i:i + window]) in grams for i in range(len(output) - window + 1))


def _grounded(labels: Sequence[str], description: str) -> List[str]:
    """Keep an AI feature label only if at least one of its terms appears in the description."""
    description_terms = set(content_terms(description))
    kept: List[str] = []
    for label in labels:
        if set(content_terms(label)) & description_terms and label not in kept:
            kept.append(label)
    return kept


def _rule_summary(title: str, features: Sequence[str]) -> str:
    name = title or "This app"
    if features:
        topics = ", ".join(feature.lower() for feature in features[:3])
        return f"{name} is a Google Play app focused on {topics}."
    return f"{name} is a Google Play app; its store description does not clearly list specific features."


def _ai_enrich(title: str, description: str) -> Optional[Dict[str, Any]]:
    prompt = (
        "You are analysing a mobile app for a product team.\n"
        f"App title: {title}\n"
        "Store description (use it for understanding only; do not copy its sentences):\n"
        f"{description[:3000]}\n\n"
        "Return a JSON object with keys:\n"
        '"summary": 2-3 sentences in your own words covering the app purpose, likely target '
        "users and core capabilities. Do not invent features the description does not support.\n"
        '"features": a list of 3 to 8 short feature labels, 2-4 words each, Title Case, for example '
        '"Expense Tracking" or "Budget Alerts". Include only features the description supports.'
    )
    data = llm_client.generate_json(prompt)
    return data if isinstance(data, dict) else None


def enrich_app(app: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(app)
    title = clean_text(app.get("title")) or str(app.get("app_id", ""))
    description = clean_text(app.get("description") or app.get("summary"))

    summary: Optional[str] = None
    source = "rule_based"
    features: List[str] = []

    ai = _ai_enrich(title, description) if description else None
    if ai:
        ai_summary = clean_text(ai.get("summary"))
        if ai_summary and not _copies_source(ai_summary, description):
            summary, source = ai_summary, "gemini"
        raw_features = ai.get("features")
        if isinstance(raw_features, list):
            cleaned = [clean_text(x) for x in raw_features if clean_text(x)]
            features = _grounded(cleaned, description)

    if not features and description:
        features = lexicon_features(description)
    if summary is None:
        summary = _rule_summary(title, features)

    result.update({
        "description_summary": summary,
        "summary_source": source,
        "feature_keywords": features[:8],
    })
    return result


def build_comparison_output(idea: str, apps, idea_keywords=None) -> Dict[str, Any]:
    """Classify first (cheap), then enrich only the matches, so unmatched apps cost no AI calls."""
    classified = classify_apps(apps or [], idea, idea_keywords)
    with ThreadPoolExecutor(max_workers=config.PARALLEL_REQUESTS) as pool:
        matches = list(pool.map(enrich_app, classified))

    categories: Dict[str, List[Dict[str, Any]]] = {name: [] for name in config.CATEGORY_ORDER}
    for match in matches:
        categories[match["category"]].append(match)

    if matches:
        status, message = "matches_found", None
    else:
        status = "no_meaningful_match"
        message = "No relevant apps were found in the search results."

    return {
        "status": status,
        "message": message,
        "idea": idea,
        "match_count": len(matches),
        "categories": categories,
        "matches": matches,
    }
