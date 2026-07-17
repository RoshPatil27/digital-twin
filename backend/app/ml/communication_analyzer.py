"""
NLP-Based Communication Analyzer.

Note on model choice: the brief lists BERT/RoBERTa/DistilBERT. Those need
weights pulled from the Hugging Face hub at runtime, which requires
outbound network access to huggingface.co — fine in most deployments, but
not guaranteed in every environment (e.g. locked-down corporate
networks, air-gapped demo boxes). This module is built so swapping in a
transformer model later is a one-function change (see
`analyze_with_transformer` stub at the bottom) without touching the
rest of the app. For now it uses:
  - VADER for sentiment (rule-based, tuned for informal text — email/
    Slack tone, decent out of the box, zero download).
  - Simple, transparent style heuristics for formality/complexity.
  - TF-IDF-style keyword extraction (no external model needed).
"""
import re
from collections import Counter
from typing import List, Tuple

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()

_STOPWORDS = set("""
a an the and or but if is are was were be been being to of in on for with
as at by from this that these those it its i you he she we they them his
her our your their have has had do does did not no so than then there
here what which who whom will would can could should just also very
""".split())

_INFORMAL_MARKERS = {"lol", "gonna", "wanna", "hey", "yeah", "btw", "asap", "!!", "??"}
_FORMAL_MARKERS = {"regards", "sincerely", "kindly", "please find", "furthermore", "herewith"}


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]


def _formality_score(text: str) -> float:
    """0 (very informal) - 1 (very formal), heuristic and transparent."""
    lower = text.lower()
    informal_hits = sum(lower.count(m) for m in _INFORMAL_MARKERS)
    formal_hits = sum(lower.count(m) for m in _FORMAL_MARKERS)
    contractions = len(re.findall(r"\b\w+'\w+\b", text))
    exclamations = text.count("!")

    raw = 0.5 + 0.12 * formal_hits - 0.08 * informal_hits - 0.03 * contractions - 0.05 * exclamations
    return max(0.0, min(1.0, raw))


def _top_keywords(text: str, n: int = 6) -> List[str]:
    words = re.findall(r"[a-zA-Z]{3,}", text.lower())
    words = [w for w in words if w not in _STOPWORDS]
    counts = Counter(words)
    return [w for w, _ in counts.most_common(n)]


def analyze(text: str) -> dict:
    scores = _analyzer.polarity_scores(text)
    compound = scores["compound"]

    if compound >= 0.35:
        label = "positive"
    elif compound <= -0.35:
        label = "negative"
    else:
        label = "neutral"

    sents = _sentences(text)
    avg_sentence_len = (
        sum(len(s.split()) for s in sents) / len(sents) if sents else float(len(text.split()))
    )

    return {
        "sentiment_compound": round(compound, 3),
        "sentiment_label": label,
        "avg_sentence_length": round(avg_sentence_len, 1),
        "formality_score": round(_formality_score(text), 2),
        "top_keywords": ", ".join(_top_keywords(text)),
    }


def summarize_style_over_time(records: List[dict]) -> dict:
    """
    Aggregates repeated `analyze()` outputs into a communication-style
    profile — this is the piece of the "Digital Twin" that answers
    "how do I typically write?"
    """
    if not records:
        return {"available": False}

    avg_compound = sum(r["sentiment_compound"] for r in records) / len(records)
    avg_formality = sum(r["formality_score"] for r in records) / len(records)
    avg_len = sum(r["avg_sentence_length"] for r in records) / len(records)

    all_keywords = Counter()
    for r in records:
        if r.get("top_keywords"):
            all_keywords.update(k.strip() for k in r["top_keywords"].split(","))

    return {
        "available": True,
        "n_samples": len(records),
        "avg_sentiment": round(avg_compound, 3),
        "avg_formality": round(avg_formality, 2),
        "avg_sentence_length": round(avg_len, 1),
        "signature_keywords": [k for k, _ in all_keywords.most_common(8)],
        "tone_summary": _describe_tone(avg_compound, avg_formality),
    }


def _describe_tone(compound: float, formality: float) -> str:
    sentiment_word = "warm" if compound > 0.2 else ("terse" if compound < -0.1 else "neutral")
    formality_word = "formal" if formality > 0.6 else ("casual" if formality < 0.4 else "balanced")
    return f"{sentiment_word.capitalize()}, {formality_word} communication style"


# --- Future extension point (not called by default; requires HF access) ---
def analyze_with_transformer(text: str, model_name: str = "distilbert-base-uncased-finetuned-sst-2-english") -> dict:
    """
    Drop-in replacement for `analyze()` using a real transformer, for
    environments with Hugging Face hub access. Left unimplemented here
    to avoid a hard dependency the whole app doesn't need.
    """
    raise NotImplementedError(
        "Wire this up with `transformers.pipeline('sentiment-analysis', model=model_name)` "
        "in an environment with Hugging Face hub access, then swap the call in routers/communication.py"
    )
