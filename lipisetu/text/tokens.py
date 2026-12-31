"""Split text into tokens. Python's \\w breaks Devanagari words at vowel signs, so use this."""

import re

_DEVANAGARI = r"[\u0900-\u0963\u0971-\u097f\u200c\u200d]+"
_LATIN = r"[A-Za-z\u00c0-\u024f]+(?:['’][A-Za-z]+)*"
_NUMBER = r"[0-9०-९]+(?:[.,:/][0-9०-९]+)*"

_TOKEN = re.compile(f"{_DEVANAGARI}|{_LATIN}|{_NUMBER}|\\S")
_WORD = re.compile(f"{_DEVANAGARI}|{_LATIN}|{_NUMBER}")


def tokenize(text: str) -> list[str]:
    """Words, numbers and single punctuation marks, in order."""
    return _TOKEN.findall(text)


def words(text: str) -> list[str]:
    """Words and numbers only."""
    return _WORD.findall(text)
