"""End-to-end Ideonix pipeline. The API should call run_idea_pipeline() and nothing else.

Time: one run stays within config.RUN_TIME_BUDGET_SECONDS (default 5 minutes).
Each stage stops starting new network or model work at its cutoff. Anything skipped or failed
is listed in the report, so incomplete coverage is shown rather than hidden.

Stages (files written to data/idea_runs/<run>/)
  1 idea understanding     -> idea.json
  2 Play Store search      -> parallel, phrase queries first
  3 store details          -> parallel, most relevant search hits first
  4 comparison             -> Exact / Strong / Partial
  5-7 reviews, cleaning and sentiment, group by group (PARALLEL_REQUESTS apps per group)
                           -> <app_id>_reviews.json, <app_id>_sentiment.json, sentiment_summary.json
  8 analytics and report   -> apps.json, comparison.csv, category_analysis.json, report.json

First run only: the sentiment model downloads on first use and can take minutes. Run this once
before timing anything:
    python -m backend.nlp.pipeline --warmup

CLI (from the project root):
    python -m backend.nlp.pipeline "expense tracker with budget alerts" --features "Expense tracking, Budget alerts"
"""
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from backend.nlp import config
from backend.nlp.analyze_saved_reviews import analyze_files, build_run_summary
from backend.nlp.budget import RunBudget, run_in_batches
from backend.nlp.category_analysis import analyze_categories
from backend.nlp.cleaning import clean_review_file
from backend.nlp.description_matching import build_idea_profile, score_app
from backend.nlp.idea_compare import build_comparison_output
from backend.nlp.idea_input import prepare_idea_input
from backend.nlp.report_builder import build_final_report
from backend.nlp.scraper import (
    build_search_queries,
    fetch_details,
    fetch_reviews,
    review_file_name,
    save_raw_reviews,
    search_apps,
)
from backend.nlp.sentiment import load_model
from backend.nlp.text_utils import safe_filename

NOT_RELEVANT = "Not relevant to the idea"
NOT_CHECKED = "Not checked (time budget)"
DETAILS_FAILED = "Store details failed"


def sentiment_file_name(app_id: str) -> str:
    return review_file_name(app_id).replace("_reviews.json", "_sentiment.json")


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def _load_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _new_run_folder(idea: str) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = config.RUNS_FOLDER / f"{stamp}_{safe_filename(idea, max_len=40)}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _write_comparison_csv(path: Path, apps: List[Dict[str, Any]]) -> None:
    fields = [
        "app_id", "title", "category", "description_relevance", "matched_terms",
        "feature_keywords", "summary_source", "review_status", "total_reviews",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for app in apps:
            writer.writerow({
                "app_id": app.get("app_id", ""),
                "title": app.get("title", ""),
                "category": app.get("category", ""),
                "description_relevance": app.get("description_relevance", ""),
                "matched_terms": "; ".join(app.get("matched_terms", [])),
                "feature_keywords": "; ".join(app.get("feature_keywords", [])),
                "summary_source": app.get("summary_source", ""),
                "review_status": app.get("review_status", ""),
                "total_reviews": app.get("total_reviews", 0),
            })


def run_idea_pipeline(
    idea: str,
    proposed_features=None,
    selected_app_ids: Optional[Sequence[str]] = None,
    additional_feature: Optional[str] = None,
    progress: Callable[[str], None] = print,
) -> Dict[str, Any]:
    budget = RunBudget()

    progress("[1/8] Understanding the idea")
    idea_result = prepare_idea_input(idea, proposed_features)
    if idea_result["status"] != "ok":
        return {"status": "error", "error": idea_result["error"]}
    run_folder = _new_run_folder(idea_result["idea"])
    _write_json(run_folder / "idea.json", idea_result)

    # 2. Search. Phrase queries run first, so if the cutoff hits, the strongest queries are done.
    queries = build_search_queries(idea_result["keywords"], idea_result["idea"])
    progress(f"[2/8] Searching Google Play: {len(queries)} queries, budget {config.RUN_TIME_BUDGET_SECONDS}s")
    candidates, skipped_pairs = search_apps(queries, budget)
    skipped_queries = sorted({query for query, _ in skipped_pairs})
    budget.record("search", queries_total=len(queries), queries_skipped=len(skipped_queries), apps_found=len(candidates))

    if selected_app_ids:
        wanted = set(selected_app_ids)
        candidates = [c for c in candidates if c["app_id"] in wanted]

    # 3. Details. Rank by title and summary first (free, already in the search results),
    #    so the most relevant apps are fetched before the cutoff.
    profile = build_idea_profile(idea_result["idea"], idea_result["keywords"])
    candidates.sort(
        key=lambda c: score_app(profile, c.get("title", ""), c.get("summary", ""))["description_relevance"],
        reverse=True,
    )
    by_id = {c["app_id"]: c for c in candidates}
    progress(f"[3/8] Fetching store details for {len(candidates)} app(s), most relevant first")
    fetched, skipped_detail_ids = run_in_batches(
        [c["app_id"] for c in candidates], fetch_details, budget, config.DETAILS_CUTOFF_SECONDS,
    )

    details: List[Dict[str, Any]] = []
    failed_detail_ids: List[str] = []
    for app_id in by_id:
        if app_id not in fetched:
            continue
        info = fetched[app_id]
        if not info:
            failed_detail_ids.append(app_id)
            continue
        if not info.get("summary"):
            info["summary"] = by_id[app_id].get("summary", "")
        info["search_query"] = by_id[app_id].get("search_query", "")
        details.append(info)
    budget.record(
        "details",
        apps_found=len(candidates),
        checked=len(details),
        failed=len(failed_detail_ids),
        skipped=len(skipped_detail_ids),
    )

    # 4. Comparison. Only the three match categories, or no match.
    progress("[4/8] Comparing apps (Exact / Strong / Partial)")
    comparison = build_comparison_output(idea_result["idea"], details, idea_result["keywords"])
    matches = comparison["matches"]
    if config.MAX_COMPETITORS is not None:
        matches = matches[: config.MAX_COMPETITORS]

    # 5-7. Reviews, cleaning and sentiment, one group at a time. A group is PARALLEL_REQUESTS apps.
    #      The budget is checked before each group, so reviews and sentiment stop together.
    progress(f"[5-7/8] Reviews and sentiment for {len(matches)} relevant app(s), groups of {config.PARALLEL_REQUESTS}")
    app_by_id = {app["app_id"]: app for app in matches}
    pending = list(app_by_id)
    reviewed_ids: List[str] = []
    failed_review_ids: List[str] = []
    skipped_review_ids: List[str] = []
    sentiment_rows: List[Dict[str, Any]] = []
    groups_run = 0

    while pending:
        if not budget.open_until(config.REVIEWS_CUTOFF_SECONDS):
            skipped_review_ids.extend(pending)
            break
        group = pending[: config.PARALLEL_REQUESTS]
        pending = pending[config.PARALLEL_REQUESTS:]
        groups_run += 1

        fetched_group, _ = run_in_batches(group, fetch_reviews, budget, config.REVIEWS_CUTOFF_SECONDS)
        group_files: List[Path] = []
        for app_id in group:
            reviews = fetched_group.get(app_id)
            if reviews is None:
                failed_review_ids.append(app_id)
                continue
            path = save_raw_reviews(run_folder, app_id, app_by_id[app_id].get("title", ""), reviews)
            clean_review_file(path)
            group_files.append(path)
            reviewed_ids.append(app_id)
        if group_files:
            sentiment_rows.extend(analyze_files(group_files))

    sentiment_by_app = {row["app_id"]: row for row in sentiment_rows}
    reviews_analysed = 0
    for app in matches:
        app_id = app["app_id"]
        if app_id in sentiment_by_app:
            sentiment = _load_json(run_folder / sentiment_file_name(app_id)) or {}
            app["reviews"] = sentiment.get("reviews", [])
            app["sentiment_percentages"] = sentiment.get("sentiment_percentages", {})
            app["review_status"] = "collected"
        else:
            app["reviews"] = []
            app["sentiment_percentages"] = {}
            app["review_status"] = "failed" if app_id in failed_review_ids else "skipped (time budget)"
        app["total_reviews"] = len(app["reviews"])
        reviews_analysed += app["total_reviews"]

    if sentiment_rows:
        build_run_summary(run_folder, sentiment_rows)
    budget.record(
        "reviews_and_sentiment",
        apps_relevant=len(matches),
        groups_run=groups_run,
        collected_for=len(reviewed_ids),
        failed=len(failed_review_ids),
        skipped=len(skipped_review_ids),
        reviews_analysed=reviews_analysed,
    )

    _write_json(
        run_folder / "apps.json",
        [{key: value for key, value in app.items() if key != "reviews"} for app in matches],
    )
    _write_comparison_csv(run_folder / "comparison.csv", matches)

    # Discovery: every app the search found, with its status. Nothing is hidden.
    category_by_app = {app["app_id"]: app["category"] for app in matches}
    details_by_id = {info["app_id"]: info for info in details}
    discovered: List[Dict[str, Any]] = []
    for candidate in candidates:
        app_id = candidate["app_id"]
        info = details_by_id.get(app_id, {})
        if app_id in category_by_app:
            category = category_by_app[app_id]
        elif app_id in details_by_id:
            category = NOT_RELEVANT
        elif app_id in skipped_detail_ids:
            category = NOT_CHECKED
        else:
            category = DETAILS_FAILED
        discovered.append({
            "app_id": app_id,
            "title": info.get("title") or candidate.get("title"),
            "developer": info.get("developer") or candidate.get("developer"),
            "store_rating": info.get("score") or candidate.get("score"),
            "summary": info.get("summary") or candidate.get("summary"),
            "category": category,
        })

    meta = {
        "queries_used": [q for q in queries if q not in skipped_queries],
        "queries_skipped": skipped_queries,
        "candidates_found": len(candidates),
        "checked": len(details),
        "details_skipped": len(skipped_detail_ids),
        "details_failed": len(failed_detail_ids),
        "relevant": len(matches),
        "reviews_collected_for": len(reviewed_ids),
        "reviews_skipped": len(skipped_review_ids),
        "discovered": discovered,
        "time": {
            "budget_seconds": config.RUN_TIME_BUDGET_SECONDS,
            "elapsed_seconds": round(budget.elapsed(), 1),
            "stages": budget.stages,
        },
    }

    # 8. Analytics and report
    progress("[8/8] Category analytics and final report")
    categories = analyze_categories(matches, idea_result["proposed_features"])
    report = build_final_report(idea_result, meta, matches, categories, additional_feature)
    _write_json(run_folder / "category_analysis.json", categories)
    _write_json(run_folder / "report.json", report)

    return {
        "status": comparison["status"],
        "run_folder": str(run_folder),
        "elapsed_seconds": round(budget.elapsed(), 1),
        "report": report,
    }


def warm_up() -> None:
    """Load the sentiment model once so the first timed run does not include the download."""
    print("Loading sentiment model (downloads on first use)...")
    load_model()
    print("Sentiment model ready.")


def main(argv: Optional[Sequence[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Run the full Ideonix pipeline for one app idea.")
    parser.add_argument("idea", nargs="?", default="", help="App idea in English, Hindi or Hinglish")
    parser.add_argument("--features", default="", help="Comma-separated proposed features")
    parser.add_argument(
        "--apps", default="",
        help="Optional comma-separated Play app IDs to analyse instead of the search results",
    )
    parser.add_argument("--additional-feature", default=None, help="Optional extra feature to assess")
    parser.add_argument("--warmup", action="store_true", help="Download and load the sentiment model, then exit")
    args = parser.parse_args(argv)

    if args.warmup:
        warm_up()
        return
    if not args.idea:
        parser.error("an idea is required unless --warmup is given")

    selected = [item.strip() for item in args.apps.split(",") if item.strip()] or None
    result = run_idea_pipeline(args.idea, args.features, selected, args.additional_feature)
    if result["status"] == "error":
        print(result["error"])
        sys.exit(1)
    print(f"\nStatus: {result['status']}")
    print(f"Elapsed: {result['elapsed_seconds']}s of {config.RUN_TIME_BUDGET_SECONDS}s budget")
    print(f"Run folder: {result['run_folder']}")


if __name__ == "__main__":
    main()
