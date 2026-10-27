"""Clean raw review files and keep up to 30 usable reviews per app.

clean_review_file() rewrites one <app_id>_reviews.json in place, so the pipeline can clean
each app as soon as its reviews arrive. clean_run_folder() does the same for a whole run.

Usage (from project root):
    python -m backend.nlp.cleaning              # latest run
    python -m backend.nlp.cleaning <run_name>   # specific run
"""
import re
import sys
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from backend.nlp import config
from backend.nlp.text_utils import clean_text

MIN_CHARS = 3
HAS_LETTER_RE = re.compile(r"[A-Za-z\u0900-\u097F]")
DEDUPE_KEY_RE = re.compile(r"[^\w\u0900-\u097F]+")


def _iso(value: Any) -> Optional[str]:
    if value in (None, ""):
        return None
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


def clean_reviews(reviews: List[Dict[str, Any]], limit: int = config.REVIEWS_PER_APP) -> List[Dict[str, Any]]:
    candidates = [raw for raw in (reviews or []) if isinstance(raw, dict)]
    # Newest first BEFORE de-duplication, so the surviving copy of a repeated review is the latest one.
    candidates.sort(key=lambda raw: _iso(raw.get("date", raw.get("review_date"))) or "", reverse=True)

    seen = set()
    usable: List[Dict[str, Any]] = []
    for raw in candidates:
        text = clean_text(raw.get("content") or raw.get("review_text"))
        if len(text) < MIN_CHARS or not HAS_LETTER_RE.search(text):
            continue  # empty, emoji-only or punctuation-only
        key = DEDUPE_KEY_RE.sub("", text.lower())
        if not key or key in seen:
            continue
        seen.add(key)
        usable.append({
            "review_id": raw.get("review_id"),
            "content": text,
            "score": raw.get("score", raw.get("rating")),
            "date": _iso(raw.get("date", raw.get("review_date"))),
            "thumbs_up": raw.get("thumbs_up", 0) or 0,
        })
    return usable[:limit]


def clean_review_file(path: Path) -> Tuple[str, int]:
    """Clean one review file in place. Returns (app_id, usable review count)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    raw = data.get("reviews", [])
    cleaned = clean_reviews(raw)
    data.setdefault("raw_count", len(raw))  # keep the first raw count across re-runs
    data["cleaned"] = True
    data["usable_count"] = len(cleaned)
    data["reviews"] = cleaned
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return data.get("app_id") or path.stem, len(cleaned)


def clean_run_folder(run_folder: Path) -> Dict[str, int]:
    stats: Dict[str, int] = {}
    for path in sorted(run_folder.glob("*_reviews.json")):
        app_id, count = clean_review_file(path)
        stats[app_id] = count
    return stats


def main(argv=None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if args:
        candidate = Path(args[0])
        run_folder = candidate if candidate.exists() else config.RUNS_FOLDER / args[0]
    else:
        from backend.nlp.analyze_saved_reviews import find_latest_run
        run_folder = find_latest_run()
    for app_id, count in clean_run_folder(run_folder).items():
        print(f"{app_id}: {count} usable reviews (max {config.REVIEWS_PER_APP})")


if __name__ == "__main__":
    main()
