"""Shared text helpers used by every NLP module.

One normalisation path everywhere, so "tracker", "tracking" and "track" compare equal,
and Hinglish or Hindi words such as "kharch" map to the same concept as "expense".
"""
import re
import unicodedata
from typing import List

URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
EMOJI_RE = re.compile(
    r"[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF"
    r"\U0000FE00-\U0000FE0F\U0000200D\U000020E3]"
)
CONTROL_RE = re.compile(
    r"[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F\u200B-\u200F\u2028-\u202E\u2060\uFEFF]"
)
SPACE_RE = re.compile(r"\s+")
WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9'-]*|[\u0900-\u097F]+")
FILENAME_RE = re.compile(r"[^\w\u0900-\u097F]+")
FILENAME_DOTS_RE = re.compile(r"[^\w.\-\u0900-\u097F]+")

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "for", "to", "of", "in", "on", "at", "with", "by",
    "from", "into", "over", "about", "is", "are", "was", "were", "be", "been", "this", "that",
    "these", "those", "it", "its", "as", "if", "so", "not", "no", "up", "out", "off", "then",
    "than", "who", "which", "what", "when", "where", "how", "why", "also", "just", "only",
    "all", "any", "some", "more", "most", "very", "each", "other", "such", "app", "apps",
    "application", "make", "made", "help", "helps", "user", "users", "using", "use", "can",
    "will", "want", "need", "needs", "get", "you", "your", "we", "our", "they", "their", "my",
    "hai", "hain", "ka", "ki", "ke", "ko", "mein", "me", "se", "aur", "ya", "ek", "karo",
    "karna", "kare", "chahiye", "liye", "wala", "wali", "waale", "mera", "meri", "apna",
    "jo", "bhi", "ho", "hoga", "hogi", "sakta", "sakti", "sakte", "bana", "banao", "hota", "hoti",
}

GENERIC_TERMS = {
    "simple", "easy", "best", "free", "daily", "smart", "new", "good", "great", "top",
    "super", "fast", "idea", "problem", "solution", "way", "ways", "better", "helpful", "useful",
}

# Hinglish / Hindi word -> canonical English concept
CONCEPT_MAP = {
    "kharch": "expense", "kharcha": "expense", "kharche": "expense", "खर्च": "expense",
    "hisab": "accounting", "hisaab": "accounting", "हिसाब": "accounting",
    "bajat": "budget", "बजट": "budget",
    "yaad": "reminder", "याद": "reminder",
    "paisa": "money", "paise": "money", "rupaye": "money", "rupees": "money",
    "पैसे": "money", "पैसा": "money",
    "dukan": "shop", "dukaan": "shop", "दुकान": "shop",
    "padhai": "study", "पढ़ाई": "study",
}

# Suffixes stripped in this order. 'ment' and 'ly' are deliberately left out so that
# "payment" and "payments" both reduce to "payment".
_SUFFIXES = ("ations", "ation", "ings", "ing", "ers", "er", "ed", "es", "s")


def clean_text(value) -> str:
    """Normalise to a single-spaced string: drop URLs, emoji and control characters."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = URL_RE.sub(" ", text)
    text = EMOJI_RE.sub(" ", text)
    text = CONTROL_RE.sub(" ", text)
    return SPACE_RE.sub(" ", text).strip()


def tokenize(text: str) -> List[str]:
    """Lower-cased word tokens (English and Devanagari)."""
    tokens = []
    for raw in WORD_RE.findall(clean_text(text)):
        token = raw.lower().rstrip("'-")
        if token.endswith("'s"):
            token = token[:-2]
        if token:
            tokens.append(token)
    return tokens


def stem(word: str) -> str:
    """Light suffix stripping. Approximate on purpose: it only needs to make
    'tracker', 'tracking', 'trackers' and 'track' compare equal."""
    w = word.lower()
    if len(w) <= 4:
        return w
    if w.endswith("ies") and len(w) > 5:
        w = w[:-3] + "y"
    else:
        for suffix in _SUFFIXES:
            if w.endswith(suffix) and len(w) - len(suffix) >= 3:
                w = w[: -len(suffix)]
                break
    if w.endswith("e") and len(w) > 4:
        w = w[:-1]
    return w


def normalize_term(word: str) -> str:
    """Concept-map then stem one word, e.g. 'kharch' -> 'expens', 'Trackers' -> 'track'."""
    lowered = word.lower()
    return stem(CONCEPT_MAP.get(lowered, lowered))


def content_words(text: str, min_len: int = 3) -> List[str]:
    """Meaningful words with stopwords and generic terms removed.
    Concept-mapped but NOT stemmed, so they can be shown to users."""
    words = []
    for token in tokenize(text):
        if len(token) < min_len or token in STOPWORDS or token in GENERIC_TERMS:
            continue
        words.append(CONCEPT_MAP.get(token, token))
    return words


def content_terms(text: str) -> List[str]:
    """Stemmed content terms. Use these for all matching."""
    return [stem(word) for word in content_words(text)]


def safe_filename(value: str, keep_dots: bool = False, max_len: int = 60) -> str:
    """Filesystem-safe name. Keeps Devanagari; keeps dots when needed (Play app IDs)."""
    pattern = FILENAME_DOTS_RE if keep_dots else FILENAME_RE
    name = pattern.sub("_", clean_text(value)).strip("_.")
    return name[:max_len] or "item"
