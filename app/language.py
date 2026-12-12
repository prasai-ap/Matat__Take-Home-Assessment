from __future__ import annotations

import re

HEBREW_RE = re.compile(r"[\u0590-\u05FF]")
LATIN_RE = re.compile(r"[A-Za-z]")


def detect_language(text: str) -> str:
    """Return `he` or `en` using script counts; unknown text defaults to English."""
    hebrew_count = len(HEBREW_RE.findall(text))
    latin_count = len(LATIN_RE.findall(text))
    return "he" if hebrew_count > latin_count else "en"


def matches_language(text: str, expected_language: str) -> bool:
    """Check that the dominant alphabet in generated text matches the question."""
    hebrew_count = len(HEBREW_RE.findall(text))
    latin_count = len(LATIN_RE.findall(text))
    if expected_language == "he":
        return hebrew_count > latin_count
    return latin_count > hebrew_count


def abstention_text(question: str) -> str:
    """Return a brief abstention in the customer's language."""
    if detect_language(question) == "he":
        return "אין לי מספיק מידע במסמכים שסופקו כדי לענות על השאלה."
    return "I do not have enough information in the supplied documents to answer that."

