"""Sentiment classification with cardiffnlp/twitter-xlm-roberta-base-sentiment.

Reviews go to the model in batches, not one call per review.
Labels are Positive, Negative and Neutral. Unclassified is used only for empty text or model errors.
"""
from functools import lru_cache
from typing import Any, Dict, List, Optional, Sequence

from backend.nlp import config
from backend.nlp.text_utils import clean_text

LABEL_MAP = {
    "label_0": "Negative", "label_1": "Neutral", "label_2": "Positive",
    "negative": "Negative", "neutral": "Neutral", "positive": "Positive",
}
ALL_LABELS = ("Positive", "Negative", "Neutral", "Unclassified")


@lru_cache(maxsize=1)
def load_model():
    """Loaded once per process. Setup errors (missing package, no network) should fail loudly."""
    from transformers import pipeline  # lazy import; the model downloads on first use
    return pipeline(
        "sentiment-analysis",
        model=config.SENTIMENT_MODEL,
        tokenizer=config.SENTIMENT_MODEL,
    )


def _unclassified(reason: str) -> Dict[str, Any]:
    return {"sentiment": "Unclassified", "confidence": None, "model_label": None, "error": reason}


def _from_prediction(prediction: Dict[str, Any]) -> Dict[str, Any]:
    raw_label = str(prediction.get("label", "")).lower()
    model_label = LABEL_MAP.get(raw_label)
    if model_label is None:
        return _unclassified(f"Unexpected model label: {raw_label}")
    score = float(prediction.get("score", 0.0))
    sentiment = model_label
    if config.SENTIMENT_LOW_CONFIDENCE_NEUTRAL and score < config.SENTIMENT_LOW_CONFIDENCE_NEUTRAL:
        sentiment = "Neutral"  # the model is unsure, so report Neutral; model_label keeps its guess
    return {
        "sentiment": sentiment,
        "confidence": round(score, 4),
        "model_label": model_label,
        "error": None,
    }


def analyze_batch(texts: Sequence[str]) -> List[Dict[str, Any]]:
    """Classify many reviews in one model pass. Output order matches input order."""
    cleaned = [clean_text(text) for text in texts]
    results: List[Optional[Dict[str, Any]]] = [None] * len(cleaned)
    pending: List[int] = []
    for index, text in enumerate(cleaned):
        if text:
            pending.append(index)
        else:
            results[index] = _unclassified("Review is empty or invalid.")

    if pending:
        model = load_model()
        try:
            predictions = model(
                [cleaned[i] for i in pending],
                batch_size=config.SENTIMENT_BATCH_SIZE,
                truncation=True,
                max_length=config.SENTIMENT_MAX_TOKENS,
            )
            for index, prediction in zip(pending, predictions):
                if isinstance(prediction, list):  # some transformers versions nest the result
                    prediction = prediction[0]
                results[index] = _from_prediction(prediction)
        except Exception as error:
            for index in pending:
                results[index] = _unclassified(f"{type(error).__name__}: {error}")

    return [result or _unclassified("No result.") for result in results]


def analyze_sentiment(review: str) -> Dict[str, Any]:
    """Single-review convenience wrapper around analyze_batch."""
    return analyze_batch([review])[0]


def summarize(results: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Counts and percentages over all analysed reviews (Unclassified included)."""
    total = len(results)
    counts = {label: 0 for label in ALL_LABELS}
    for result in results:
        label = result.get("sentiment") or "Unclassified"
        counts[label] = counts.get(label, 0) + 1
    percentages = {
        label: round(count * 100 / total, 1) if total else 0.0
        for label, count in counts.items()
    }
    return {
        "total_reviews": total,
        "sentiment_counts": counts,
        "sentiment_percentages": percentages,
    }
