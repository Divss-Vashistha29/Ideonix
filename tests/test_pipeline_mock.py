"""Offline tests for the Ideonix pipeline. No Play Store, model download or API key needed.

Run from the project root:
    python tests/test_pipeline_mock.py
"""
import json
import pathlib
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.nlp import config  # noqa: E402
import backend.nlp.analyze_saved_reviews as asr  # noqa: E402
import backend.nlp.pipeline as pl  # noqa: E402
import backend.nlp.scraper as sc  # noqa: E402

IDEA = "An expense tracker app with budget alerts for students who forget bills"
FEATURES = "Expense tracking, Budget alerts, Monthly report, Bill reminders"


def set_config(budget, search_cut, details_cut, reviews_cut):
    config.RUNS_FOLDER = pathlib.Path(tempfile.mkdtemp())
    config.RUN_TIME_BUDGET_SECONDS = budget
    config.SEARCH_CUTOFF_SECONDS = search_cut
    config.DETAILS_CUTOFF_SECONDS = details_cut
    config.REVIEWS_CUTOFF_SECONDS = reviews_cut
    config.REQUEST_PAUSE_SECONDS = 0.02


def install_fakes(delay=0.0, sentiment_delay=0.0):
    """Replace network and model calls with fast, deterministic fakes."""

    def fake_search(query, lang=None, country=None, n_hits=None):
        time.sleep(delay)
        return [
            {"appId": f"com.{query.replace(' ', '')}.{lang}{i}", "title": f"Expense {query} {i}",
             "summary": f"expense tracker budget alerts {query}", "developer": "Dev", "score": 4.0}
            for i in range(3)
        ]

    def fake_app(app_id, lang=None, country=None):
        time.sleep(delay)
        return {"title": f"Expense Tracker {app_id[-6:]}", "developer": "Dev", "score": 4.1,
                "description": "Track expenses, set budget alerts, monthly reports and bill reminders.",
                "summary": "Expense tracker with budget alerts."}

    def fake_reviews(app_id, lang=None, country=None, sort=None, count=None):
        time.sleep(delay)
        now = datetime(2026, 10, 1)
        batch = [
            {"reviewId": f"{app_id}-{lang}-{j}",
             "content": f"expense tracking {j} works, budget alerts broken" if j % 2 else f"expense feature {j} is great",
             "score": 4, "at": now.replace(day=(j % 27) + 1), "thumbsUpCount": 0}
            for j in range(40)
        ]
        return batch, None

    def fake_sentiment(texts):
        time.sleep(sentiment_delay)
        return [{"sentiment": "Negative" if "broken" in t else "Positive", "confidence": 0.9,
                 "model_label": "fake", "error": None} for t in texts]

    sc.play_search = fake_search
    sc.play_app = fake_app
    sc.play_reviews = fake_reviews
    asr.analyze_batch = fake_sentiment


def test_full_run_no_skipping():
    """Generous budget: every query, every app and every relevant app's reviews get processed."""
    set_config(budget=300, search_cut=60, details_cut=140, reviews_cut=215)
    install_fakes()
    result = pl.run_idea_pipeline(IDEA, FEATURES, progress=lambda m: None)
    discovery = result["report"]["2_competitor_discovery"]
    coverage = discovery["coverage"]

    assert result["status"] == "matches_found"
    assert coverage["queries_skipped"] == []
    assert coverage["reviews_skipped"] == 0
    assert len(discovery["all_found_apps"]) == discovery["candidates_found"]
    review_files = list(pathlib.Path(result["run_folder"]).glob("*_reviews.json"))
    assert len(review_files) == len(discovery["relevant_apps"]) > 0
    assert all(len(json.loads(p.read_text(encoding="utf-8"))["reviews"]) <= 30 for p in review_files)
    print("  full run: ok")


def test_tight_budget_skips_and_reports():
    """Tight cutoffs: the run stops near the budget and reports what it skipped."""
    set_config(budget=4, search_cut=1, details_cut=2, reviews_cut=3)
    install_fakes(delay=0.4)
    started = time.monotonic()
    result = pl.run_idea_pipeline(IDEA, FEATURES, progress=lambda m: None)
    wall = time.monotonic() - started
    discovery = result["report"]["2_competitor_discovery"]

    assert wall < 4 + 2.0, f"budget overrun: {wall:.1f}s"
    assert discovery["coverage"]["queries_skipped"], "expected skipped queries"
    assert len(discovery["all_found_apps"]) == discovery["candidates_found"]
    categories = Counter(app["category"] for app in discovery["all_found_apps"])
    assert categories[pl.NOT_CHECKED] > 0, "expected unchecked apps to be labelled"
    print(f"  tight budget: ok ({wall:.1f}s)")


def test_slow_sentiment_respects_budget():
    """Slow sentiment: review groups stop starting after the cutoff and skipped apps are reported."""
    set_config(budget=5, search_cut=1, details_cut=2, reviews_cut=3)
    install_fakes(delay=0.05, sentiment_delay=1.0)
    started = time.monotonic()
    result = pl.run_idea_pipeline(IDEA, FEATURES, progress=lambda m: None)
    wall = time.monotonic() - started
    coverage = result["report"]["2_competitor_discovery"]["coverage"]

    assert wall < 5 + 1.5, f"budget overrun: {wall:.1f}s"
    assert coverage["reviews_skipped"] > 0
    assert (pathlib.Path(result["run_folder"]) / "sentiment_summary.json").exists()
    print(f"  slow sentiment: ok ({wall:.1f}s)")


def test_no_match_path():
    """No relevant apps: status is no_meaningful_match and categories stay empty."""
    set_config(budget=300, search_cut=60, details_cut=140, reviews_cut=215)
    install_fakes()
    sc.play_search = lambda *a, **k: []
    result = pl.run_idea_pipeline("quantum blockchain trading bot", "", progress=lambda m: None)
    assert result["status"] == "no_meaningful_match"
    assert result["report"]["3_comparison_results"]["categories"] == {}
    print("  no-match path: ok")


def test_comparison_only_three_categories():
    """Comparison output may contain only Exact, Strong and Partial Match."""
    set_config(budget=300, search_cut=60, details_cut=140, reviews_cut=215)
    install_fakes()
    result = pl.run_idea_pipeline(IDEA, FEATURES, progress=lambda m: None)
    allowed = {"Exact Match", "Strong Match", "Partial Match"}
    assert set(result["report"]["3_comparison_results"]["categories"]) <= allowed
    print("  three categories only: ok")


if __name__ == "__main__":
    tests = [
        test_full_run_no_skipping,
        test_tight_budget_skips_and_reports,
        test_slow_sentiment_respects_budget,
        test_no_match_path,
        test_comparison_only_three_categories,
    ]
    for test in tests:
        print(test.__name__)
        test()
    print("\nALL TESTS PASSED")
