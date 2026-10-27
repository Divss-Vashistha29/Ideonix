"""Offline checks for each NLP module. No Play Store, model download or API key needed.

Run from the project root:
    python tests\\test_modules.py
"""
import json
import os
import pathlib
import sys
import tempfile
import traceback

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
os.environ.pop("GEMINI_API_KEY", None)  # force the rule-based paths in every test

from backend.nlp import config  # noqa: E402
from backend.nlp import llm_client  # noqa: E402
from backend.nlp import sentiment  # noqa: E402
import backend.nlp.analyze_saved_reviews as asr  # noqa: E402
import backend.nlp.scraper as sc  # noqa: E402
from backend.nlp.budget import RunBudget, run_in_batches, safe  # noqa: E402
from backend.nlp.category_analysis import analyze_categories  # noqa: E402
from backend.nlp.cleaning import clean_review_file, clean_reviews  # noqa: E402
from backend.nlp.description_matching import build_idea_profile, classify_apps, classify_match, score_app  # noqa: E402
from backend.nlp.feature_matching import (  # noqa: E402
    NOT_LISTED, SUPPORTED, evidence_level, link_reviews_to_features,
    match_idea_features, mentions_feature, sentiment_lean,
)
from backend.nlp.idea_compare import build_comparison_output, lexicon_features  # noqa: E402
from backend.nlp.idea_input import detect_language, normalize_features, prepare_idea_input  # noqa: E402
from backend.nlp.report_builder import _layer_plan, assess_additional_feature, build_final_report  # noqa: E402
from backend.nlp.text_utils import (  # noqa: E402
    clean_text, content_words, normalize_term, safe_filename, stem, tokenize,
)


def test_config():
    assert config.RUN_TIME_BUDGET_SECONDS == 300
    assert (config.SEARCH_CUTOFF_SECONDS < config.DETAILS_CUTOFF_SECONDS
            < config.REVIEWS_CUTOFF_SECONDS < config.RUN_TIME_BUDGET_SECONDS)
    assert config.CATEGORY_ORDER == ("Exact Match", "Strong Match", "Partial Match")
    thresholds = [threshold for threshold, _ in config.MATCH_THRESHOLDS]
    assert thresholds == sorted(thresholds, reverse=True)
    assert config.DETAIL_CANDIDATES is None and config.MAX_COMPETITORS is None


def test_text_utils():
    assert clean_text("Good app 😍 https://x.com  ok") == "Good app ok"
    assert stem("trackers") == stem("tracking") == stem("track") == "track"
    assert stem("payments") == stem("payment") == "payment"
    assert normalize_term("kharch") == normalize_term("expense")
    assert "tracker" in tokenize("My Expense Tracker")
    assert "expense" in content_words("An expense tracker app with budget alerts")
    assert "app" not in content_words("An expense tracker app")
    assert safe_filename("com.google.android", keep_dots=True) == "com.google.android"
    assert "/" not in safe_filename("a/b:c*d")


def test_llm_disabled_without_key():
    assert llm_client.is_enabled() is False
    assert llm_client.generate_json("anything") is None
    assert llm_client.generate_text("anything") is None


def test_budget_batches():
    results, skipped = run_in_batches([1, 2, 3, 4, 5], lambda x: x * 2, RunBudget(60), cutoff=60)
    assert results == {1: 2, 2: 4, 3: 6, 4: 8, 5: 10}
    assert skipped == []
    results, skipped = run_in_batches([1, 2, 3], lambda x: x, RunBudget(60), cutoff=0)
    assert results == {} and skipped == [1, 2, 3]
    assert safe(lambda x: 1 / 0)(1) is None


def test_idea_input():
    assert detect_language("An expense tracker app") == "en"
    assert detect_language("मेरा खर्च ट्रैक करने का ऐप") == "hi"
    assert detect_language("mera kharch track karne ka app chahiye hai") == "hinglish"
    assert normalize_features("Expense tracking, expense tracking , Budget alerts") == ["Expense tracking", "Budget alerts"]
    assert prepare_idea_input("   ")["status"] == "error"
    result = prepare_idea_input(
        "An expense tracker app with budget alerts for students who forget bills",
        "Expense tracking, Budget alerts",
    )
    assert result["status"] == "ok"
    assert "expense tracker" in result["keywords"]
    assert result["overview"]["target_audience"] == "Students"
    assert result["overview"]["summary_source"] == "rule_based"
    assert result["proposed_features"] == ["Expense tracking", "Budget alerts"]


def test_matching_categories():
    assert classify_match(0.70) == "Exact Match"
    assert classify_match(0.40) == "Strong Match"
    assert classify_match(0.20) == "Partial Match"
    assert classify_match(0.05) == "No Meaningful Match Found"
    idea = "An expense tracker app with budget alerts"
    apps = [
        {"app_id": "com.exp", "title": "Expense Tracker",
         "description": "Track expenses, set budget alerts and monthly reports."},
        {"app_id": "com.yoga", "title": "Yoga Daily",
         "description": "Morning yoga routines and breathing exercises."},
    ]
    matches = classify_apps(apps, idea, [])
    assert [m["app_id"] for m in matches] == ["com.exp"]
    assert matches[0]["category"] in {"Exact Match", "Strong Match", "Partial Match"}
    profile = build_idea_profile(idea, [])
    assert score_app(profile, "Expense Tracker", "")["description_relevance"] > 0


def test_feature_matching():
    rows = match_idea_features(["Expense tracking", "Bill reminders"], ["Expense Tracking"])
    assert rows[0]["status"] == SUPPORTED
    assert rows[1]["status"] == NOT_LISTED
    assert mentions_feature({"budget", "alert"}, "Budget Alerts") is True
    assert mentions_feature({"weather"}, "Budget Alerts") is False
    reviews = [
        {"content": "Budget alerts never arrive", "sentiment": "Negative"},
        {"content": "Budget alert feature is broken", "sentiment": "Negative"},
        {"content": "Budget alerts work well", "sentiment": "Positive"},
    ]
    linked = link_reviews_to_features(reviews, ["Budget Alerts"])["Budget Alerts"]
    assert linked["mentions"] == 3 and linked["Negative"] == 2 and linked["Positive"] == 1
    assert sentiment_lean(3, 0) == "Positive majority"
    assert sentiment_lean(0, 3) == "Negative majority"
    assert sentiment_lean(1, 1) == "Insufficient evidence"
    assert sentiment_lean(2, 2) == "Mixed"
    assert evidence_level(0) == "none"
    assert evidence_level(2) == "weak"
    assert evidence_level(3) == "solid"


def test_idea_compare():
    features = lexicon_features("Track your expenses and set budget alerts with monthly reports")
    assert "Expense Tracking" in features
    assert "Budget Planning" in features
    apps = [
        {"app_id": "com.exp", "title": "Expense Tracker",
         "description": "Track expenses, set budget alerts and monthly reports.", "summary": ""},
        {"app_id": "com.yoga", "title": "Yoga Daily", "description": "Morning yoga routines.", "summary": ""},
    ]
    output = build_comparison_output("An expense tracker app with budget alerts", apps, [])
    assert output["status"] == "matches_found"
    assert set(output["categories"].keys()) == {"Exact Match", "Strong Match", "Partial Match"}
    assert output["match_count"] == 1
    assert output["matches"][0]["summary_source"] == "rule_based"
    empty = build_comparison_output("quantum blockchain trading bot", apps, [])
    assert empty["status"] == "no_meaningful_match"
    assert empty["message"]


def test_cleaning():
    raw = [
        {"review_id": "1", "content": "Good app 😍 https://x.com", "date": "2026-10-01T10:00:00"},
        {"review_id": "2", "content": "Good app", "date": "2026-10-02T10:00:00"},
        {"review_id": "3", "content": "🙂🙂🙂", "date": "2026-10-04T10:00:00"},
        {"review_id": "4", "content": "ok", "date": "2026-10-05T10:00:00"},
    ]
    cleaned = clean_reviews(raw)
    assert len(cleaned) == 1
    assert cleaned[0]["content"] == "Good app" and cleaned[0]["review_id"] == "2"
    many = [{"content": f"review number {i} is fine", "date": f"2026-01-{(i % 27) + 1:02d}T00:00:00"}
            for i in range(50)]
    assert len(clean_reviews(many)) == 30
    path = pathlib.Path(tempfile.mkdtemp()) / "com.a_reviews.json"
    path.write_text(json.dumps({"app_id": "com.a", "title": "A", "reviews": raw}), encoding="utf-8")
    app_id, count = clean_review_file(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert app_id == "com.a" and count == 1
    assert data["cleaned"] is True and data["usable_count"] == 1


def test_sentiment_mapping_and_summary():
    assert sentiment._from_prediction({"label": "LABEL_2", "score": 0.9})["sentiment"] == "Positive"
    low = sentiment._from_prediction({"label": "label_0", "score": 0.4})
    assert low["sentiment"] == "Neutral" and low["model_label"] == "Negative"
    assert sentiment._from_prediction({"label": "weird", "score": 0.9})["sentiment"] == "Unclassified"
    assert sentiment.analyze_batch([]) == []
    assert sentiment.analyze_batch(["", "   "])[0]["sentiment"] == "Unclassified"
    summary = sentiment.summarize([
        {"sentiment": "Positive"}, {"sentiment": "Negative"},
        {"sentiment": "Negative"}, {"sentiment": "Neutral"},
    ])
    assert summary["sentiment_counts"]["Negative"] == 2
    assert summary["sentiment_percentages"]["Negative"] == 50.0


def test_analyze_files_and_summary():
    asr.analyze_batch = lambda texts: [
        {"sentiment": "Negative" if "broken" in t else "Positive", "confidence": 0.9,
         "model_label": "fake", "error": None}
        for t in texts
    ]
    folder = pathlib.Path(tempfile.mkdtemp())
    path = folder / "com.a_reviews.json"
    path.write_text(json.dumps({"app_id": "com.a", "title": "A", "reviews": [
        {"content": "budget alerts broken", "score": 1},
        {"content": "expense tracking is great", "score": 5},
    ]}), encoding="utf-8")
    rows = asr.analyze_files([path])
    assert rows[0]["app_id"] == "com.a" and rows[0]["total_reviews"] == 2
    assert (folder / "com.a_sentiment.json").exists()
    summary = asr.build_run_summary(folder, rows)
    assert summary["sentiment_counts"]["Negative"] == 1
    assert summary["sentiment_counts"]["Positive"] == 1
    assert (folder / "sentiment_summary.json").exists()


def test_category_analysis():
    apps = [{
        "app_id": "com.a", "title": "Expense Manager", "description_relevance": 0.8,
        "feature_keywords": ["Expense Tracking", "Budget Planning"], "category": "Exact Match",
        "reviews": [
            {"content": "expense tracking is easy", "sentiment": "Positive"},
            {"content": "expense entry is fast", "sentiment": "Positive"},
            {"content": "expenses view is clear", "sentiment": "Positive"},
            {"content": "budget planning is broken", "sentiment": "Negative"},
            {"content": "budget planning crashes", "sentiment": "Negative"},
            {"content": "budget planning lag, slow", "sentiment": "Negative"},
        ],
    }]
    blocks = analyze_categories(apps, ["Expense tracking", "Bill reminders"])
    assert list(blocks.keys()) == ["Exact Match"]
    block = blocks["Exact Match"]
    assert "Expense Tracking" in block["strengths"]
    assert "Budget Planning" in block["weaknesses"]
    assert "Bill reminders" in block["market_gaps"]


def test_report_builder():
    plan = _layer_plan("Bill reminders")
    assert set(plan.keys()) == {"frontend", "backend", "database", "security", "processing"}
    idea_result = prepare_idea_input("An expense tracker app with budget alerts", "Expense tracking")
    meta = {
        "queries_used": [], "queries_skipped": [], "candidates_found": 0, "checked": 0,
        "relevant": 0, "reviews_collected_for": 0, "discovered": [], "time": {},
    }
    report = build_final_report(idea_result, meta, [], {}, None)
    assert list(report.keys()) == [
        "1_idea_overview", "2_competitor_discovery", "3_comparison_results",
        "4_category_analytics", "5_ai_improvement_recommendations",
        "6_additional_feature_impact", "7_final_report",
    ]
    assert report["3_comparison_results"]["status"] == "no_meaningful_match"
    assert report["3_comparison_results"]["label"] == "No Meaningful Match Found"
    extra = assess_additional_feature("Bill reminders", idea_result, [])
    assert extra["source"] == "rule_based"
    assert extra["feature"] == "Bill reminders"


def test_scraper_queries_and_search():
    config.REQUEST_PAUSE_SECONDS = 0.0
    queries = sc.build_search_queries(
        ["expense tracker", "budget alerts", "expense"],
        "An expense tracker app with budget alerts",
    )
    assert queries[:2] == ["expense tracker", "budget alerts"]
    assert len(queries) == len({q.lower() for q in queries})

    def fake_search(query, lang=None, country=None, n_hits=None):
        return [
            {"appId": "com.one", "title": "One", "summary": "s", "developer": "D", "score": 4.0},
            {"appId": "com.two", "title": "Two", "summary": "s", "developer": "D", "score": 4.0},
        ]

    sc.play_search = fake_search
    found, skipped = sc.search_apps(queries[:3], RunBudget(60), cutoff=60)
    assert [app["app_id"] for app in found] == ["com.one", "com.two"]
    assert skipped == []
    found, skipped = sc.search_apps(queries[:3], RunBudget(60), cutoff=0)
    assert found == [] and len(skipped) == 3 * len(config.PLAY_LANGUAGES)

    def fake_app(app_id, lang=None, country=None):
        return {"title": "Expense  Tracker", "developer": "D", "score": 4.1,
                "description": "Track expenses.", "summary": "x"}

    sc.play_app = fake_app
    info = sc.fetch_details("com.one")
    assert info["app_id"] == "com.one" and info["title"] == "Expense Tracker"

    folder = pathlib.Path(tempfile.mkdtemp())
    path = sc.save_raw_reviews(folder, "com.a.b", "A", [{"content": "x"}])
    assert path.name == "com.a.b_reviews.json" and path.exists()


if __name__ == "__main__":
    print("=== Ideonix module tests (offline) ===")
    tests = [
        test_config, test_text_utils, test_llm_disabled_without_key, test_budget_batches,
        test_idea_input, test_matching_categories, test_feature_matching, test_idea_compare,
        test_cleaning, test_sentiment_mapping_and_summary, test_analyze_files_and_summary,
        test_category_analysis, test_report_builder, test_scraper_queries_and_search,
    ]
    failed = []
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except Exception as error:
            failed.append(test.__name__)
            print(f"FAIL  {test.__name__}: {type(error).__name__}: {error}")
            traceback.print_exc()
    print()
    if failed:
        print(f"{len(failed)} test(s) failed: {', '.join(failed)}")
        sys.exit(1)
    print(f"ALL {len(tests)} MODULE TESTS PASSED")
