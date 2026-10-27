"""Google Play collection: competitor search, app details and raw reviews.

Plain functions with no interactive input. Parallelism and the time budget are handled by
the pipeline (backend/nlp/budget.py), not here.
Requires: pip install google-play-scraper
"""
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from google_play_scraper import Sort
from google_play_scraper import app as play_app
from google_play_scraper import reviews as play_reviews
from google_play_scraper import search as play_search

from backend.nlp import config
from backend.nlp.budget import RunBudget, run_in_batches
from backend.nlp.text_utils import clean_text, safe_filename


def _retry(func, *args, tries: int = 2, **kwargs):
    """Retry a transient failure once, after a 1-second pause."""
    last_error: Exception = RuntimeError("no attempts made")
    for attempt in range(1, tries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as error:
            last_error = error
            if attempt < tries:
                time.sleep(attempt)
    raise last_error


def build_search_queries(idea_keywords: Sequence[str], idea_text: str) -> List[str]:
    """One query per distinct keyword (phrases come first), plus a short version of the idea.

    Play returns a single results page per query, so the number of distinct queries
    decides how many apps can be found.
    """
    queries: List[str] = []
    seen = set()
    short_idea = " ".join(clean_text(idea_text).split()[:6])
    for candidate in [*idea_keywords, short_idea]:
        query = clean_text(candidate)
        if query and query.lower() not in seen:
            seen.add(query.lower())
            queries.append(query)
    return queries


def search_apps(
    queries: Sequence[str],
    budget: RunBudget,
    cutoff: Optional[float] = None,
    languages: Sequence[str] = config.PLAY_LANGUAGES,
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str]]]:
    """Search every (query, language) pair in parallel, in query-priority order.

    Returns (unique apps in search-rank order, (query, language) pairs that were skipped).
    """
    cutoff = config.SEARCH_CUTOFF_SECONDS if cutoff is None else cutoff
    pairs = [(query, lang) for query in queries for lang in languages]

    def run(pair: Tuple[str, str]):
        query, lang = pair
        time.sleep(config.REQUEST_PAUSE_SECONDS)
        return _retry(
            play_search, query,
            lang=lang, country=config.PLAY_COUNTRY, n_hits=config.SEARCH_HITS_PER_QUERY,
        ) or []

    results, skipped = run_in_batches(pairs, run, budget, cutoff)

    found: List[Dict[str, Any]] = []
    seen_ids = set()
    for pair in pairs:
        hits = results.get(pair)
        if not hits:
            continue
        for item in hits:
            app_id = item.get("appId")
            if not app_id or app_id in seen_ids:
                continue
            seen_ids.add(app_id)
            found.append({
                "app_id": app_id,
                "title": clean_text(item.get("title")),
                "developer": item.get("developer"),
                "score": item.get("score"),
                "summary": clean_text(item.get("summary")),
                "search_query": pair[0],
            })
    return found, skipped


def fetch_details(app_id: str) -> Optional[Dict[str, Any]]:
    """Store details used for matching. Returns None if the request fails."""
    try:
        data = _retry(play_app, app_id, lang="en", country=config.PLAY_COUNTRY)
    except Exception as error:
        print(f"Details failed for {app_id}: {type(error).__name__}: {error}")
        return None
    time.sleep(config.REQUEST_PAUSE_SECONDS)
    return {
        "app_id": app_id,
        "title": clean_text(data.get("title")),
        "developer": data.get("developer"),
        "genre": data.get("genre"),
        "score": data.get("score"),
        "ratings": data.get("ratings"),
        "reviews_count": data.get("reviews"),
        "installs": data.get("installs"),
        "released": data.get("released"),
        "last_updated": data.get("updated"),
        "description": clean_text(data.get("description")),
        "summary": clean_text(data.get("summary")),
    }


def fetch_reviews(app_id: str) -> List[Dict[str, Any]]:
    """Raw reviews from each configured language, de-duplicated by review id.
    Cleaning later keeps the newest 30 usable reviews. Raises on total failure."""
    collected: List[Dict[str, Any]] = []
    seen_ids = set()
    failures = 0
    for lang in config.PLAY_LANGUAGES:
        try:
            batch, _ = _retry(
                play_reviews, app_id,
                lang=lang, country=config.PLAY_COUNTRY,
                sort=Sort.NEWEST, count=config.REVIEW_FETCH_PER_LANG,
            )
        except Exception as error:
            failures += 1
            print(f"Reviews failed for {app_id} ({lang}): {type(error).__name__}: {error}")
            continue
        time.sleep(config.REQUEST_PAUSE_SECONDS)
        for item in batch or []:
            review_id = item.get("reviewId")
            if review_id:
                if review_id in seen_ids:
                    continue
                seen_ids.add(review_id)
            posted = item.get("at")
            collected.append({
                "review_id": review_id,
                "content": item.get("content") or "",
                "score": item.get("score"),
                "date": posted.isoformat() if hasattr(posted, "isoformat") else posted,
                "thumbs_up": item.get("thumbsUpCount", 0),
                "language_setting": lang,
            })
    if failures == len(config.PLAY_LANGUAGES):
        raise RuntimeError(f"all review requests failed for {app_id}")
    return collected


def review_file_name(app_id: str) -> str:
    return f"{safe_filename(app_id, keep_dots=True)}_reviews.json"


def save_raw_reviews(run_folder: Path, app_id: str, title: str, reviews: List[Dict[str, Any]]) -> Path:
    path = run_folder / review_file_name(app_id)
    payload = {"app_id": app_id, "title": title, "cleaned": False, "reviews": reviews}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return path
