"""Stand-in retriever for the walking skeleton. Never use it for reported results."""

import math
from collections import Counter
from collections.abc import Iterable

from lipisetu.contracts import Passage
from lipisetu.pipeline.interfaces import Hit
from lipisetu.query import ProcessedQuery
from lipisetu.text import fold
from lipisetu.text.tokens import words


class MockRetriever:
    """Scores passages by the rarity of the query words they contain."""

    def __init__(self, passages: Iterable[Passage], use_transliteration: bool) -> None:
        self._words = {p.pid: set(words(fold(f"{p.title} {p.text}"))) for p in passages}
        self._document_count = Counter(w for found in self._words.values() for w in found)
        self._use_transliteration = use_transliteration

    def search(self, query: ProcessedQuery, k: int) -> list[Hit]:
        text = query.search_text if self._use_transliteration else query.normalized
        terms = set(words(fold(text)))
        weight = {
            t: math.log(1 + len(self._words) / self._document_count[t])
            for t in terms
            if t in self._document_count
        }
        hits = [
            Hit(pid, sum(weight[t] for t in terms & found)) for pid, found in self._words.items()
        ]
        return sorted((h for h in hits if h.score > 0), key=lambda h: (-h.score, h.pid))[:k]
