"""Split normalized article text into passages on sentence boundaries."""

import re

MAX_WORDS = 200
TARGET_WORDS = 150

# A sentence ends at a danda, question or exclamation mark, or at a paragraph break.
_SENTENCE = re.compile(r"[^।?!\n]*[।?!]+[)\"'”’]*|[^।?!\n]+")
_DEVANAGARI = re.compile(r"[\u0900-\u097f]")
_LETTER_OR_SIGN = re.compile(r"[^\W\d_]|[\u0900-\u0903\u093a-\u094f\u0962\u0963]")


def sentences(text: str) -> list[str]:
    return [s for m in _SENTENCE.finditer(text) if (s := m[0].strip()) and re.search(r"\w", s)]


def _pieces(sentence: str) -> list[list[str]]:
    """The words of a sentence, cut only if it is longer than a whole passage."""
    words = sentence.split()
    if len(words) <= MAX_WORDS:
        return [words]
    return [words[i : i + TARGET_WORDS] for i in range(0, len(words), TARGET_WORDS)]


def split_passages(text: str) -> list[str]:
    """Split into passages of similar size, about 100-200 words each.

    Sentences are never cut unless one is longer than a passage. An article shorter than 200
    words becomes one passage.
    """
    units = [
        words
        for sentence in sentences(text)
        for words in (
            [sentence.split()] if len(sentence.split()) <= MAX_WORDS else _pieces(sentence)
        )
    ]
    total = sum(map(len, units))
    if total <= MAX_WORDS:
        return [" ".join(w for unit in units for w in unit)] if units else []

    target = total / max(2, round(total / TARGET_WORDS))
    passages, current = [], []
    remaining = total
    for unit in units:
        # Close the passage when that lands nearer the target than adding this sentence.
        overshoot = len(current) + len(unit) - target
        too_long = len(current) + len(unit) > MAX_WORDS
        if current and (too_long or (overshoot > target - len(current) and remaining > target / 2)):
            passages.append(" ".join(current))
            current = []
        current = current + unit
        remaining -= len(unit)
    # A short tail joins the passage before it when the result still fits.
    if passages and len(passages[-1].split()) + len(current) <= MAX_WORDS and len(current) < 60:
        passages[-1] += " " + " ".join(current)
    else:
        passages.append(" ".join(current))
    return passages


def devanagari_share(text: str) -> float:
    letters = _LETTER_OR_SIGN.findall(text)
    return len(_DEVANAGARI.findall("".join(letters))) / len(letters) if letters else 0.0
