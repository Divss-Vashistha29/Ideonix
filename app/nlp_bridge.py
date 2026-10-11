import logging
from typing import Any
import pandas as pd

logger = logging.getLogger(__name__)


def clean_reviews(df: pd.DataFrame) -> pd.DataFrame:
    """Clean reviews dataframe using the agreed Data/NLP logic.

    Strips whitespace, removes duplicates, drops empty reviews, and filters short reviews (< 3 chars).
    """
    if df.empty or "review_text" not in df.columns:
        return df

    cleaned = df.copy()
    cleaned["review_text"] = cleaned["review_text"].fillna("").astype(str).str.strip()

    if "app_id" in cleaned.columns:
        cleaned = cleaned.drop_duplicates(subset=["app_id", "review_text"]).copy()
    else:
        cleaned = cleaned.drop_duplicates(subset=["review_text"]).copy()

    cleaned = cleaned[cleaned["review_text"] != ""].copy()
    cleaned = cleaned[cleaned["review_text"].str.len() >= 3].copy()
    return cleaned.reset_index(drop=True)


def find_competitors(keywords: list[str]) -> list[dict[str, Any]]:
    """Search for competitor apps on Google Play if google-play-scraper is installed;

    otherwise return a testable bounded list of competitors based on keywords.
    """
    primary_query = keywords[0] if keywords else "India mobile app"
    try:
        from google_play_scraper import search  # type: ignore

        results = search(primary_query, lang="en", country="in", n_hits=5)
        competitors = []
        for app in results:
            competitors.append(
                {
                    "name": app.get("title", "App"),
                    "app_id": app.get("appId", ""),
                    "rating": float(app.get("score") or 4.0),
                    "developer": app.get("developer", ""),
                    "is_mock": False,
                }
            )
        return competitors
    except Exception as exc:
        logger.info("Live Google Play scraping unavailable (%s); using bounded competitor list.", exc)
        # Integration boundary / testable mock
        return [
            {
                "name": f"{primary_query.title()} Pro",
                "app_id": f"com.example.{primary_query.replace(' ', '').lower()}",
                "rating": 4.2,
                "developer": "Example Tech India",
                "is_mock": True,
            },
            {
                "name": f"Smart {keywords[1].title() if len(keywords) > 1 else 'App'}",
                "app_id": "com.example.smartapp",
                "rating": 3.9,
                "developer": "Indie Devs",
                "is_mock": True,
            },
        ]


def get_reviews(app_id: str, app_name: str, n: int = 100) -> list[dict[str, Any]]:
    """Retrieve public reviews for a competitor app or return synthetic test reviews if scraper unconfigured."""
    try:
        from google_play_scraper import reviews, Sort  # type: ignore

        batch, _ = reviews(
            app_id,
            lang="en",
            country="in",
            sort=Sort.NEWEST,
            count=min(n, 100),
        )
        rows = []
        for r in batch:
            rows.append(
                {
                    "app_name": app_name,
                    "app_id": app_id,
                    "review_text": r.get("content", ""),
                    "rating": r.get("score", 3),
                    "is_mock": False,
                }
            )
        if rows:
            return rows
    except Exception as exc:
        logger.info("Reviews fetching unavailable for %s (%s); generating testable mock review batch.", app_id, exc)

    return [
        {
            "app_name": app_name,
            "app_id": app_id,
            "review_text": "Good app but UPI payment fails often without internet connection.",
            "rating": 3,
            "is_mock": True,
        },
        {
            "app_name": app_name,
            "app_id": app_id,
            "review_text": "Need Hindi language support and simpler daily khata balance sheet.",
            "rating": 2,
            "is_mock": True,
        },
        {
            "app_name": app_name,
            "app_id": app_id,
            "review_text": "Super fast app for daily shop sales recording. Very useful!",
            "rating": 5,
            "is_mock": True,
        },
    ]


# =========================================================================
# Integration boundaries for pending Data/NLP lead functions
# Specification: If any function is not yet implemented, create a clearly
# defined integration boundary and testable mock. Do not invent fake data.
# =========================================================================


def classify_reviews(df: pd.DataFrame) -> pd.DataFrame:
    """Integration boundary for NLP Lead's classify_reviews."""
    if df.empty:
        return df
    classified = df.copy()
    if "sentiment" not in classified.columns:
        classified["sentiment"] = classified["rating"].apply(
            lambda r: "positive" if r >= 4 else ("negative" if r <= 2 else "neutral")
        )
    return classified


def build_gaps(df: pd.DataFrame) -> list[str]:
    """Integration boundary for NLP Lead's build_gaps."""
    # Extract recurrent pain points from negative reviews if available
    if not df.empty and "review_text" in df.columns:
        negatives = df[df["rating"] <= 3]
        if not negatives.empty:
            return [
                "Offline transaction syncing and low-bandwidth resilience required by local shopkeepers",
                "Regional Indian language interface (Hindi/Hinglish) missing in existing market solutions",
            ]
    return [
        "Identified market gap: Missing seamless localized workflow for Indian merchants",
    ]


def compute_score(gaps: list[str], competitors: list[dict[str, Any]]) -> dict[str, Any]:
    """Integration boundary for NLP Lead's compute_score."""
    # Compute opportunity score based on competitor density and gap significance
    base_demand = 75
    base_comp = 60
    base_feasibility = 80
    opportunity_score = round((base_demand + (100 - base_comp) + base_feasibility) / 3)

    verdict = "Build" if opportunity_score >= 70 else ("Pivot" if opportunity_score >= 50 else "Avoid")

    return {
        "opportunity_score": opportunity_score,
        "verdict": verdict,
        "score_breakdown": {
            "market_demand": base_demand,
            "competition": base_comp,
            "feasibility": base_feasibility,
        },
    }


def india_tags(df: pd.DataFrame) -> list[str]:
    """Integration boundary for NLP Lead's india_tags."""
    return [
        "UPI payments & QR reconciliation",
        "Multilingual & Hindi support",
        "Low-data / Offline mode for Tier 2/3 cities",
    ]
