"""Batched sentiment analysis for saved review files.

analyze_files() classifies the given review files in one batched model pass and writes
<app_id>_sentiment.json for each app. The pipeline calls it group by group, so the time
budget can stop it between groups. The CLI runs the whole latest run folder.

Usage (from project root):
    python -m backend.nlp.analyze_saved_reviews              # latest run
    python -m backend.nlp.analyze_saved_reviews <run_name>   # specific run
"""
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from backend.nlp import config
from backend.nlp.sentiment import analyze_batch, summarize

SENTIMENT_LABELS = ("Positive", "Negative", "Neutral", "Unclassified")


def find_latest_run(runs_folder: Path = config.RUNS_FOLDER) -> Path:
    if not runs_folder.exists():
        raise FileNotFoundError(f"Runs folder not found: {runs_folder}")
    runs = [
        folder for folder in runs_folder.iterdir()
        if folder.is_dir() and any(folder.glob("*_reviews.json"))
    ]
    if not runs:
        raise FileNotFoundError("No run folder with *_reviews.json files was found.")
    return max(runs, key=lambda folder: folder.stat().st_mtime)


def _review_text(review: Dict[str, Any]) -> str:
    return review.get("content") or review.get("review_text") or ""


def analyze_files(paths: Sequence[Path]) -> List[Dict[str, Any]]:
    """Classify all reviews in the given files in ONE batched model pass.
    Writes <app_id>_sentiment.json next to each input file. Returns one row per app."""
    loaded = []
    texts: List[str] = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        reviews = [review for review in data.get("reviews", []) if isinstance(review, dict)]
        loaded.append((path, data, reviews))
        texts.extend(_review_text(review) for review in reviews)

    predictions = analyze_batch(texts)

    cursor = 0
    app_rows: List[Dict[str, Any]] = []
    for path, data, reviews in loaded:
        analysed: List[Dict[str, Any]] = []
        for review in reviews:
            prediction = predictions[cursor]
            cursor += 1
            analysed.append({
                "review_id": review.get("review_id"),
                "content": _review_text(review),
                "score": review.get("score", review.get("rating")),
                "date": review.get("date", review.get("review_date")),
                **prediction,
            })
        app_summary = summarize(analysed)
        output = {
            "app_id": data.get("app_id", ""),
            "title": data.get("title", ""),
            "source_file": path.name,
            **app_summary,
            "reviews": analysed,
        }
        out_path = path.with_name(path.name.replace("_reviews.json", "_sentiment.json"))
        out_path.write_text(
            json.dumps(output, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        app_rows.append({
            "app_id": output["app_id"],
            "title": output["title"],
            "total_reviews": output["total_reviews"],
            "sentiment_counts": output["sentiment_counts"],
            "sentiment_percentages": output["sentiment_percentages"],
        })
    return app_rows


def build_run_summary(run_folder: Path, app_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Totals and percentages across apps, written to sentiment_summary.json."""
    totals = {
        label: sum(row["sentiment_counts"].get(label, 0) for row in app_rows)
        for label in SENTIMENT_LABELS
    }
    total_reviews = sum(row["total_reviews"] for row in app_rows)
    summary = {
        "run_folder": run_folder.name,
        "apps_processed": len(app_rows),
        "total_reviews": total_reviews,
        "sentiment_counts": totals,
        "sentiment_percentages": {
            label: round(count * 100 / total_reviews, 1) if total_reviews else 0.0
            for label, count in totals.items()
        },
        "apps": app_rows,
    }
    (run_folder / "sentiment_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    return summary


def analyze_run(run_folder: Path) -> Dict[str, Any]:
    files = sorted(run_folder.glob("*_reviews.json"))
    if not files:
        raise FileNotFoundError(f"No *_reviews.json files in {run_folder}")
    return build_run_summary(run_folder, analyze_files(files))


def main(argv: Optional[Sequence[str]] = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    if args:
        candidate = Path(args[0])
        run_folder = candidate if candidate.exists() else config.RUNS_FOLDER / args[0]
    else:
        run_folder = find_latest_run()

    summary = analyze_run(run_folder)
    print(f"Run: {summary['run_folder']} | apps: {summary['apps_processed']} | "
          f"reviews: {summary['total_reviews']}")
    for label in SENTIMENT_LABELS:
        count = summary["sentiment_counts"][label]
        pct = summary["sentiment_percentages"][label]
        print(f"  {label}: {count} ({pct}%)")


if __name__ == "__main__":
    main()
