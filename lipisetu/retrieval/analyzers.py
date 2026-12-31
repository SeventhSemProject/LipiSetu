"""Three ways to turn text into BM25 terms. Passages and queries must use the same one.

raw    whole words after fold()
stem   the same words without common Nepali endings: नेपालको -> नेपाल
char4  runs of 4 characters inside each word, so words with small differences still share terms
"""

import re
from collections.abc import Callable, Collection
from functools import lru_cache

from lipisetu.text import fold
from lipisetu.text.tokens import words

Analyzer = Callable[[list[str]], list[str]]
"""Takes the words from fold_words() and returns BM25 terms."""

# Case endings and the plural, which Nepali writes joined to the noun. After fold(), so सँग is
# संग. Longest first. Verb endings are left alone: cutting them needs a dictionary.
_ENDINGS = """
    हरू हरु को का की ले लाई मा बाट देखि सम्म संग संगै सित द्वारा भित्र बाहिर माथि मुनि तिर पट्टि
    तर्फ सहित बिना विना लगायत अनुसार मध्ये बीच
""".split()  # noqa: SIM905
_ENDINGS.sort(key=len, reverse=True)
_LETTER = re.compile("[\u0904-\u0939\u0958-\u0961]")
_MIN_LETTERS = 2


@lru_cache(maxsize=500_000)
def stem(word: str) -> str:
    """Cut endings one after another (घरहरूमा -> घरहरू -> घर) while 2 letters or more remain."""
    for ending in _ENDINGS:
        if word.endswith(ending):
            rest = word[: -len(ending)]
            if len(_LETTER.findall(rest)) >= _MIN_LETTERS:
                return stem(rest)
    return word


@lru_cache(maxsize=500_000)
def char_ngrams(word: str, n: int = 4) -> tuple[str, ...]:
    """_ marks the start and end of the word. A short word is one term."""
    marked = f"_{word}_"
    return tuple(marked[i : i + n] for i in range(max(1, len(marked) - n + 1)))


ANALYZERS: dict[str, Analyzer] = {
    "raw": lambda words: words,
    "stem": lambda words: [stem(w) for w in words],
    "char4": lambda words: [gram for w in words for gram in char_ngrams(w)],
}


def fold_words(text: str, skip: Collection[str] = ()) -> list[str]:
    """skip turns off rules of fold(), for the normalizer ablation."""
    return words(fold(text, skip))
