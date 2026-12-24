"""Pick which retrieved chunks may be cited.

Vector distance finds candidates. A question-word score then keeps the chunks that actually match the question, so a nearby but unrelated section is not cited.
"""

import re

STOP = {
    "the",
    "and",
    "for",
    "you",
    "your",
    "what",
    "when",
    "which",
    "should",
    "with",
    "from",
    "that",
    "this",
    "have",
    "does",
    "did",
    "are",
    "was",
    "how",
    "why",
    "can",
    "may",
    "not",
    "any",
    "all",
}


def words(text: str) -> list[str]:
    return [
        word
        for word in re.findall(r"[a-z0-9]+", text.lower())
        if len(word) > 2 and word not in STOP
    ]


def score(question: str, hit: dict) -> int:
    asked = words(question)
    section = hit["section"].lower()
    body = hit["content"].lower()
    title_hits = sum(1 for word in asked if word in section)
    body_hits = sum(1 for word in asked if word in body)
    return title_hits * 3 + body_hits


MIN_COVER = 0.5


def supported(question: str, hits: list[dict]) -> bool:
    asked = words(question)
    if not asked or not hits:
        return False
    blob = " ".join(f"{hit['section']} {hit['content']}" for hit in hits).lower()
    found = sum(1 for word in asked if word in blob)
    return found / len(asked) >= MIN_COVER


def select_hits(
    question: str,
    hits: list[dict],
    max_distance: float,
    max_gap: float,
) -> list[dict]:
    close = [hit for hit in hits if hit["distance"] <= max_distance]
    if not close:
        return []
    ranked = sorted(close, key=lambda hit: (-score(question, hit), hit["distance"]))
    best = score(question, ranked[0])
    if best > 0:
        return [hit for hit in ranked if score(question, hit) == best]
    nearest = min(hit["distance"] for hit in close)
    return [hit for hit in close if hit["distance"] <= nearest + max_gap]
