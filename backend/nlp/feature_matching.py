"""Feature-level comparison and review-to-feature linkage.

- Idea features are compared with app feature keywords by shared stemmed terms, not exact strings.
- A review is linked to a feature when enough of the feature's terms appear in it.
  The link keeps the review's sentiment, so each feature gets Positive / Negative / Neutral counts.
- A feature is described as 'not evidenced' only when neither store data nor reviews mention it.
"""
from typing import Any, Dict, Iterable, List, Sequence

from backend.nlp import config
from backend.nlp.text_utils import clean_text, content_terms

SUPPORTED = "Supported by app"
PARTIAL = "Partially supported"
NOT_LISTED = "Not in app's feature list"
EXCERPT_CHARS = 140


def feature_terms(label: str) -> set:
    return set(content_terms(label))


def feature_similarity(idea_label: str, app_label: str) -> float:
    idea_terms = feature_terms(idea_label)
    app_terms = feature_terms(app_label)
    if not idea_terms or not app_terms:
        return 0.0
    return len(idea_terms & app_terms) / min(len(idea_terms), len(app_terms))


def match_idea_features(idea_features: Sequence[str], app_features: Sequence[str]) -> List[Dict[str, Any]]:
    rows = []
    for idea_label in idea_features:
        best_label, best = None, 0.0
        for app_label in app_features or []:
            score = feature_similarity(idea_label, app_label)
            if score > best:
                best_label, best = app_label, score
        if best >= 0.6:
            status = SUPPORTED
        elif best >= 0.3:
            status = PARTIAL
        else:
            status = NOT_LISTED
        rows.append({
            "idea_feature": idea_label,
            "best_app_feature": best_label,
            "similarity": round(best, 2),
            "status": status,
        })
    return rows


def mentions_feature(review_terms: set, label: str) -> bool:
    """Short labels need one shared term; longer user-written features need two."""
    terms = feature_terms(label)
    if not terms:
        return False
    needed = 1 if len(terms) <= 2 else 2
    return len(terms & review_terms) >= needed


def _excerpt(text: str) -> str:
    text = clean_text(text)
    if len(text) <= EXCERPT_CHARS:
        return text
    return text[:EXCERPT_CHARS].rsplit(" ", 1)[0] + "…"


def link_reviews_to_features(reviews: Iterable[Dict[str, Any]], labels: Iterable[str]) -> Dict[str, Dict[str, Any]]:
    """Count linked reviews per feature by sentiment and keep up to two excerpts per sentiment."""
    labels = list(dict.fromkeys(labels))
    stats = {
        label: {
            "mentions": 0,
            "Positive": 0,
            "Negative": 0,
            "Neutral": 0,
            "Unclassified": 0,
            "examples": {"Positive": [], "Negative": []},
        }
        for label in labels
    }
    for review in reviews:
        content = review.get("content") or ""
        terms = set(content_terms(content))
        if not terms:
            continue
        sentiment = review.get("sentiment") or "Unclassified"
        for label in labels:
            if not mentions_feature(terms, label):
                continue
            entry = stats[label]
            entry["mentions"] += 1
            entry[sentiment] = entry.get(sentiment, 0) + 1
            examples = entry["examples"]
            if sentiment in examples and len(examples[sentiment]) < 2:
                examples[sentiment].append(_excerpt(content))
    return stats


def evidence_level(mentions: int) -> str:
    if mentions == 0:
        return "none"
    if mentions < config.FEATURE_MIN_MENTIONS:
        return "weak"
    return "solid"


def sentiment_lean(positive: int, negative: int) -> str:
    """Majority rule over decided reviews (Neutral is left out of the decision)."""
    decided = positive + negative
    if decided < config.FEATURE_MIN_MENTIONS:
        return "Insufficient evidence"
    if positive / decided >= config.MAJORITY_SHARE:
        return "Positive majority"
    if negative / decided >= config.MAJORITY_SHARE:
        return "Negative majority"
    return "Mixed"
