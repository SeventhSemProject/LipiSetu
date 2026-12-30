"""Word counts from the passages, used to rank transliteration candidates.

lipisetu/pipeline/build_word_counts.py makes the file this reads.
"""

import math
from pathlib import Path

from lipisetu.text import fold


class WordCounts:
    """Log-probability of a word, compared in folded form."""

    def __init__(self, counts: dict[str, int]) -> None:
        self._counts = counts
        self._log_total = math.log(sum(counts.values()) + len(counts) + 1)

    @classmethod
    def load(cls, path: Path) -> "WordCounts":
        lines = path.read_text(encoding="utf-8").splitlines()
        return cls({word: int(n) for word, n in (line.split("\t") for line in lines)})

    def log_probability(self, word: str) -> float:
        return math.log(self._counts.get(fold(word), 0) + 1) - self._log_total
