"""Relevance scoring and Exact / Strong / Partial category assignment.

score = 0.60 * coverage of idea terms in the store text
      + 0.25 * coverage of idea terms in the app title
      + 0.15 * overlap of adjacent term pairs (phrases such as "expense tracker")

Terms are stemmed and concept-mapped first, so "tracker", "tracking" and "kharch"
line up with "track" and "expense". Thresholds live in config.MATCH_THRESHOLDS.
"""
from typing import Any, Dict, List, Sequence, Set, Tuple

from backend.nlp import config
from backend.nlp.text_utils import content_terms, content_words, stem

Bigram = Tuple[str, str]


def _bigrams(sequence: Sequence[str]) -> Set[Bigram]:
    return set(zip(sequence, sequence[1:]))


def build_idea_profile(idea: str, idea_keywords: Sequence[str] = ()) -> Dict[str, Any]:
    words = content_words(idea)
    for keyword in idea_keywords or []:
        words.extend(content_words(keyword))
    display: Dict[str, str] = {}
    for word in words:
        display.setdefault(stem(word), word)
    return {
        "terms": set(display),
        "display": display,
        "bigrams": _bigrams([stem(word) for word in content_words(idea)]),
    }


def score_app(profile: Dict[str, Any], title: str, description: str) -> Dict[str, Any]:
    idea_terms = profile["terms"]
    title_terms = set(content_terms(title))
    description_terms = content_terms(description)
    app_terms = set(description_terms) | title_terms
    if not idea_terms or not app_terms:
        return {"description_relevance": 0.0, "matched_terms": [], "score_breakdown": {}}

    coverage = len(idea_terms & app_terms) / len(idea_terms)
    title_coverage = len(idea_terms & title_terms) / len(idea_terms)
    idea_bigrams = profile["bigrams"]
    phrase_overlap = (
        len(idea_bigrams & _bigrams(description_terms)) / len(idea_bigrams)
        if idea_bigrams else 0.0
    )
    score = min(1.0, 0.60 * coverage + 0.25 * title_coverage + 0.15 * phrase_overlap)
    return {
        "description_relevance": round(score, 4),
        "matched_terms": sorted(
            profile["display"].get(term, term) for term in idea_terms & app_terms
        ),
        "score_breakdown": {
            "coverage": round(coverage, 3),
            "title_coverage": round(title_coverage, 3),
            "phrase_overlap": round(phrase_overlap, 3),
        },
    }


def classify_match(score: float) -> str:
    for threshold, category in config.MATCH_THRESHOLDS:
        if score >= threshold:
            return category
    return config.CATEGORY_NONE


def classify_apps(apps, idea: str, idea_keywords=None) -> List[Dict[str, Any]]:
    """Return only apps that reach a category, best score first."""
    profile = build_idea_profile(idea, idea_keywords or [])
    results = []
    for app in apps or []:
        description = app.get("description") or app.get("summary") or ""
        scored = score_app(profile, app.get("title", ""), description)
        category = classify_match(scored["description_relevance"])
        if category == config.CATEGORY_NONE:
            continue
        item = dict(app)
        item.update(scored)
        item["category"] = category
        results.append(item)
    return sorted(results, key=lambda item: item["description_relevance"], reverse=True)
