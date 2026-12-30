"""Tag each token with its script and language.

Devanagari and numbers are recognised by their characters. Latin words are scored by a
logistic regression over character n-grams (Romanized Nepali vs English), trained by
scripts/text/train_script_id.py and stored as plain JSON weights. Very short grammar words
(cha, ho, ko) look like English names, so they come from a fixed list instead.
"""

import json
import math
import re
from collections.abc import Sequence
from enum import StrEnum
from functools import cache, lru_cache
from pathlib import Path
from typing import NamedTuple

from lipisetu.contracts import DetectedScript
from lipisetu.text.function_words import function_words
from lipisetu.text.tokens import tokenize

WEIGHTS_PATH = Path(__file__).with_name("script_id_weights.json")
_MAX_NGRAM = 5
# How much a word's Latin neighbours count, compared with the word itself.
_CONTEXT_WEIGHT = 0.5
_FUNCTION_WORD_SCORE = 3.0

_HAS_DEVANAGARI = re.compile(r"[\u0904-\u0939\u0958-\u0961\u0971-\u097f]")
_HAS_LATIN = re.compile(r"[A-Za-z\u00c0-\u024f]")
_HAS_DIGIT = re.compile(r"[0-9०-९]")


class Tag(StrEnum):
    DEVANAGARI = "dev"
    ROMANIZED = "rom"
    ENGLISH = "eng"
    NUMBER = "num"
    OTHER = "other"


class Token(NamedTuple):
    text: str
    tag: Tag


def features(word: str) -> list[str]:
    """Character n-grams of length 1-5 with word edges marked, plus the whole word."""
    marked = f"^{word}$"
    grams = {
        marked[i : i + n]
        for n in range(1, _MAX_NGRAM + 1)
        for i in range(len(marked) - n + 1)
        if marked[i : i + n] not in "^$"
    }
    return sorted(grams | {marked})


@cache
def _model() -> tuple[float, dict[str, float]]:
    data = json.loads(WEIGHTS_PATH.read_text(encoding="utf-8"))
    return data["bias"], data["weights"]


def _score(word: str) -> float:
    if word in function_words():
        return _FUNCTION_WORD_SCORE
    bias, weights = _model()
    return bias + sum(weights.get(f, 0.0) for f in features(word))


@lru_cache(maxsize=50_000)
def nepali_probability(word: str) -> float:
    """Probability that a Latin-script word is Romanized Nepali, without context."""
    return 1 / (1 + math.exp(-_score(word.lower())))


def tag_tokens(tokens: Sequence[str]) -> list[Token]:
    """Tag tokens. A Latin word also looks at the Latin words next to it."""
    scores = [_score(t.lower()) if _HAS_LATIN.search(t) else None for t in tokens]
    tagged = []
    for i, token in enumerate(tokens):
        score = scores[i]
        if score is not None:
            near = [
                s for s in (*scores[max(0, i - 1) : i], *scores[i + 1 : i + 2]) if s is not None
            ]
            if near:
                # Capped, so one very certain neighbour cannot decide alone.
                score += _CONTEXT_WEIGHT * sum(max(-3.0, min(3.0, s)) for s in near) / len(near)
            tag = Tag.ROMANIZED if score >= 0 else Tag.ENGLISH
        elif _HAS_DEVANAGARI.search(token):
            tag = Tag.DEVANAGARI
        elif _HAS_DIGIT.search(token):
            tag = Tag.NUMBER
        else:
            tag = Tag.OTHER
        tagged.append(Token(token, tag))
    return tagged


def tag_text(text: str) -> list[Token]:
    return tag_tokens(tokenize(text))


def detect_script(tokens: Sequence[Token]) -> DetectedScript:
    """One label for a whole query. Numbers and punctuation do not count."""
    kinds = {t.tag for t in tokens} & {Tag.DEVANAGARI, Tag.ROMANIZED, Tag.ENGLISH}
    if len(kinds) > 1:
        return DetectedScript.MIXED
    return {
        Tag.DEVANAGARI: DetectedScript.DEVANAGARI,
        Tag.ROMANIZED: DetectedScript.ROMANIZED,
        Tag.ENGLISH: DetectedScript.ENGLISH,
    }.get(next(iter(kinds), None), DetectedScript.UNKNOWN)
