"""Central settings for the Ideonix NLP pipeline.

Tunable numbers live here, so thresholds can change without editing logic files.
None means "no count cap". Time limits are always applied (see RUN_TIME_BUDGET_SECONDS).
"""
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FOLDER = PROJECT_ROOT / "data"
RUNS_FOLDER = DATA_FOLDER / "idea_runs"

# Time budget for one full run
RUN_TIME_BUDGET_SECONDS = 300         # hard target: 5 minutes
SEARCH_CUTOFF_SECONDS = 60            # no new search requests start after this
DETAILS_CUTOFF_SECONDS = 140          # no new store-detail requests start after this
REVIEWS_CUTOFF_SECONDS = 215          # no new review requests start after this; the rest is for sentiment and report

# Google Play collection
PLAY_COUNTRY = "in"
PLAY_LANGUAGES = ("en", "hi")         # Hindi pass only adds reviews not already collected
SEARCH_HITS_PER_QUERY = 30            # upper bound per query; Play returns one results page per query
DETAIL_CANDIDATES = None              # None = fetch details for every app the searches return
MAX_COMPETITORS = None                # None = reviews and sentiment for every relevant app
REVIEWS_PER_APP = 30                  # usable (cleaned) reviews kept per app
REVIEW_FETCH_PER_LANG = 60            # oversample so cleaning can still reach 30
PARALLEL_REQUESTS = 4                 # requests in flight at once
REQUEST_PAUSE_SECONDS = 0.3           # small pause before each request, to stay polite to Play

# Sentiment (cardiffnlp XLM-R; labels Positive / Negative / Neutral)
SENTIMENT_MODEL = "cardiffnlp/twitter-xlm-roberta-base-sentiment"
SENTIMENT_BATCH_SIZE = 16
SENTIMENT_MAX_TOKENS = 256
SENTIMENT_LOW_CONFIDENCE_NEUTRAL = 0.60  # below this confidence -> Neutral (0 disables)

# Competitor categories (only these three appear in comparison results)
CATEGORY_EXACT = "Exact Match"
CATEGORY_STRONG = "Strong Match"
CATEGORY_PARTIAL = "Partial Match"
CATEGORY_NONE = "No Meaningful Match Found"
CATEGORY_ORDER = (CATEGORY_EXACT, CATEGORY_STRONG, CATEGORY_PARTIAL)
MATCH_THRESHOLDS = (                  # checked top to bottom
    (0.65, CATEGORY_EXACT),
    (0.35, CATEGORY_STRONG),
    (0.15, CATEGORY_PARTIAL),
)

# Feature and category analytics
FEATURE_MIN_MENTIONS = 3              # fewer mentions -> "insufficient evidence"
MAJORITY_SHARE = 0.60                 # share needed to call a feature positive or negative

# Gemini (optional). Without GEMINI_API_KEY the rule-based fallbacks are used.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
