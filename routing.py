import re

import numpy as np

STOPWORDS = {
    "and", "the", "for", "all", "on", "in", "of", "to", "a", "an", "with",
    "off", "above", "during", "are", "our", "your", "from", "this", "that",
}


def simple_stem(word: str) -> str:
    """Crude cleanup so 'discounts' and 'discount' count as the same word."""
    if word.endswith("ing") and len(word) > 5:
        return word[:-3]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {simple_stem(w) for w in words if w not in STOPWORDS and len(w) > 2}


def score_agent(post_text: str, manifesto: str) -> tuple[float, list[str]]:
    """Keyword method. Returns (score between 0 and 1, the words that matched)."""
    post_words = tokenize(post_text)
    interest_words = tokenize(manifesto)
    if not interest_words:
        return 0.0, []
    matched = sorted(post_words & interest_words)
    return round(len(matched) / len(interest_words), 2), matched


def cosine_score(a: list[float], b: list[float]) -> float:
    """Meaning method. Closer to 1 = more similar."""
    va, vb = np.array(a), np.array(b)
    return float(np.dot(va, vb) / (np.linalg.norm(va) * np.linalg.norm(vb)))