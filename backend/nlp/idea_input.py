"""Idea understanding: normalise the idea, detect language, extract keywords, build the overview.

Outputs feed the Idea Overview section, the Play Store search queries and the matching step.
"""
import re
from typing import Any, Dict, List, Optional, Sequence, Union

from backend.nlp import llm_client
from backend.nlp.text_utils import clean_text, content_words, tokenize

HINGLISH_MARKERS = {
    "hai", "hain", "ka", "ki", "ke", "ko", "mein", "aur", "chahiye", "karna", "wala",
    "liye", "kare", "sakte", "bana", "banao", "apna", "mera", "meri", "bhi",
}

PROBLEM_CUES = (
    "problem", "issue", "struggle", "difficult", "hard to", "forget", "waste",
    "confus", "lose", "miss", "pareshan", "dikkat", "takleef",
)

AUDIENCE_HINTS = {
    "student": "Students", "students": "Students", "parent": "Parents", "parents": "Parents",
    "teacher": "Teachers", "teachers": "Teachers", "farmer": "Farmers", "farmers": "Farmers",
    "shopkeeper": "Shopkeepers", "shopkeepers": "Shopkeepers",
    "freelancer": "Freelancers", "freelancers": "Freelancers",
    "doctor": "Doctors", "doctors": "Doctors", "patient": "Patients", "patients": "Patients",
    "housewife": "Homemakers", "housewives": "Homemakers", "kids": "Kids",
    "children": "Children", "elderly": "Older adults", "travellers": "Travellers",
    "travelers": "Travellers", "employees": "Employees", "workers": "Workers",
    "drivers": "Drivers", "developers": "Developers", "customers": "Customers",
    "sellers": "Sellers", "bachhe": "Children", "bachhon": "Children",
    "chhatra": "Students", "vidyarthi": "Students", "dukandar": "Shopkeepers",
}


def detect_language(text: str) -> str:
    has_devanagari = bool(re.search(r"[\u0900-\u097F]", text))
    has_latin = bool(re.search(r"[A-Za-z]", text))
    if has_devanagari and has_latin:
        return "mixed"
    if has_devanagari:
        return "hi"
    if len(set(tokenize(text)) & HINGLISH_MARKERS) >= 2:
        return "hinglish"
    return "en"


def _split_clauses(text: str) -> List[str]:
    return [part.strip() for part in re.split(r"[.!?;,\n]+", text) if part.strip()]


def _split_sentences(text: str) -> List[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]


def extract_keywords(idea: str, features: Sequence[str] = (), max_keywords: Optional[int] = None) -> List[str]:
    """Adjacent meaningful word pairs first (search-friendly phrases), then single words.
    Pairs are built inside one clause only, so unrelated words are not joined."""
    phrases: List[str] = []
    singles: List[str] = []
    for text in [idea, *features]:
        for clause in _split_clauses(text):
            tokens = tokenize(clause)
            for first, second in zip(tokens, tokens[1:]):
                first_words, second_words = content_words(first), content_words(second)
                if first_words and second_words:  # both must be content words, and truly adjacent
                    phrase = f"{first_words[0]} {second_words[0]}"
                    if phrase not in phrases:
                        phrases.append(phrase)
            for word in content_words(clause):
                if word not in singles:
                    singles.append(word)
    keywords = phrases + singles
    return keywords if max_keywords is None else keywords[:max_keywords]


def infer_problem(idea: str, keywords: Sequence[str]) -> str:
    for sentence in _split_sentences(idea):
        lowered = sentence.lower()
        if any(cue in lowered for cue in PROBLEM_CUES):
            return sentence
    topic = ", ".join(keywords[:3]) if keywords else "their everyday task"
    return f"Users need a simpler way to handle {topic}."


def infer_audience(idea: str) -> str:
    labels: List[str] = []
    for token in tokenize(idea):
        label = AUDIENCE_HINTS.get(token)
        if label and label not in labels:
            labels.append(label)
    return ", ".join(labels) if labels else "General users (not specified in the idea)"


def _rule_summary(keywords: Sequence[str], features: Sequence[str]) -> str:
    topic = ", ".join(keywords[:3]) if keywords else "a user need"
    text = f"This is an app idea focused on {topic}."
    if features:
        text += f" Planned features: {', '.join(features[:5])}."
    return text


def _overview_prompt(idea: str, features: Sequence[str]) -> str:
    feature_text = "; ".join(features) if features else "none given"
    return (
        "You are helping a product team understand an app idea. "
        "The idea may be written in English, Hindi or Hinglish.\n"
        f"Idea: {idea}\n"
        f"Proposed features: {feature_text}\n\n"
        'Return a JSON object with keys: "summary" (2-3 sentences in plain English: what the app '
        'does and why it helps), "problem_statement" (one sentence), "target_audience" '
        "(a short phrase). Do not add features that are not in the idea or the feature list."
    )


def build_overview(idea: str, features: Sequence[str], keywords: Sequence[str]) -> Dict[str, Any]:
    summary = _rule_summary(keywords, features)
    problem = infer_problem(idea, keywords)
    audience = infer_audience(idea)
    source = "rule_based"

    data = llm_client.generate_json(_overview_prompt(idea, features))
    if isinstance(data, dict) and clean_text(data.get("summary")):
        summary = clean_text(data.get("summary"))
        problem = clean_text(data.get("problem_statement")) or problem
        audience = clean_text(data.get("target_audience")) or audience
        source = "gemini"

    return {
        "summary": summary,
        "summary_source": source,
        "problem_statement": problem,
        "target_audience": audience,
        "proposed_features": list(features),
    }


def normalize_features(value: Union[str, Sequence[str], None]) -> List[str]:
    """Accepts a comma/newline string or a list. Removes blanks and case-insensitive duplicates."""
    if not value:
        return []
    items = re.split(r"[,;\n]", value) if isinstance(value, str) else list(value)
    seen = set()
    result: List[str] = []
    for item in items:
        text = clean_text(item)
        if text and text.lower() not in seen:
            seen.add(text.lower())
            result.append(text)
    return result


def prepare_idea_input(idea: str, proposed_features=None, language: str = "auto") -> Dict[str, Any]:
    normalized = clean_text(idea)
    features = normalize_features(proposed_features)
    if not normalized:
        return {
            "status": "error",
            "error": "Please enter an app idea.",
            "idea": "",
            "keywords": [],
            "proposed_features": features,
        }
    keywords = extract_keywords(normalized, features)
    return {
        "status": "ok",
        "idea": normalized,
        "language": language if language != "auto" else detect_language(normalized),
        "proposed_features": features,
        "keywords": keywords,
        "overview": build_overview(normalized, features, keywords),
    }
