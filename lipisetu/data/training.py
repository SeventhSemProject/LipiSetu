"""Clean question-passage pairs for Method B and give each one a form."""

import re
from collections import Counter

from lipisetu.data.noise import NoiseGenerator
from lipisetu.data.passages import devanagari_share

FORMS = ("dev", "rom_itrans", "dev", "rom_uroman")  # half Devanagari, a quarter each romanized

# Letters outside Devanagari and Latin are translation errors in the source.
_FOREIGN = re.compile(r"[^\W\d_a-zA-Z\u00c0-\u024f\u0900-\u097f]")


def is_clean_question(text: str) -> bool:
    words = text.split()
    return (
        3 <= len(words) <= 25
        and text.endswith("?")
        and not _FOREIGN.search(text)
        and devanagari_share(text) >= 0.8
        # The same word again and again is a sign of failed machine translation.
        and max(Counter(w.strip(",।?") for w in words).values()) <= max(2, len(words) // 4)
    )


def is_clean_context(text: str) -> bool:
    return (
        25 <= len(text.split()) <= 300
        and not _FOREIGN.search(text)
        and (devanagari_share(text) >= 0.7)
    )


def make_query(text: str, form: str, noise: NoiseGenerator) -> tuple[str, list[str]]:
    """The query in the given form, and the noise operations used."""
    if form == "dev":
        return text, []
    noisy = noise.romanize(text, form)
    return noisy.text, noisy.noise_ops
