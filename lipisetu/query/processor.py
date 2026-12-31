"""Turn a typed query into what the retrievers need.

The API and the evaluation both call this, so the demo and the benchmark behave the same.
"""

import logging
import time
from dataclasses import dataclass
from functools import cache

from lipisetu.contracts import DetectedScript
from lipisetu.query.config import EnglishPolicy, QueryConfig, load_query_config
from lipisetu.query.transliterate import IndicXlit, Transliterator, TransliteratorUnavailable
from lipisetu.text import normalize
from lipisetu.text.script_id import Tag, detect_script, tag_text

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProcessedToken:
    text: str
    tag: Tag
    candidates: tuple[str, ...] = ()
    """Devanagari spellings, best first. Empty if the word was not transliterated."""


@dataclass(frozen=True)
class ProcessedQuery:
    raw: str
    normalized: str
    """The query as typed, cleaned. Dense retrievers and plain BM25 search this."""
    detected_script: DetectedScript
    tokens: tuple[ProcessedToken, ...]
    transliterations: tuple[str, ...]
    """The whole query in Devanagari, best first. Empty if nothing was transliterated."""
    search_text: str
    """What Method A gives to BM25: every form of every word, separated by spaces."""
    transliterator_ok: bool
    """False if Roman words were left as typed because the model could not be loaded."""
    timings_ms: dict[str, float]


class QueryProcessor:
    def __init__(
        self, config: QueryConfig | None = None, transliterator: Transliterator | None = None
    ) -> None:
        self.config = config or load_query_config()
        self._transliterator = transliterator
        if transliterator is None:
            try:
                self._transliterator = IndicXlit(self.config)
            except TransliteratorUnavailable as exc:
                log.warning("Method A will not transliterate: %s", exc)

    def process(self, query: str) -> ProcessedQuery:
        start = time.perf_counter()
        normalized = normalize(query)
        normalized_at = time.perf_counter()
        tagged = tag_text(normalized)
        tagged_at = time.perf_counter()

        convert = {Tag.ROMANIZED}
        if self.config.english_policy is not EnglishPolicy.KEEP:
            convert.add(Tag.ENGLISH)
        positions = [i for i, token in enumerate(tagged) if token.tag in convert]
        candidates: dict[int, tuple[str, ...]] = {}
        if positions and self._transliterator is not None:
            found = self._transliterator.candidates(
                [tagged[i].text for i in positions], self.config.top_k
            )
            candidates = dict(zip(positions, found, strict=True))
        tokens = tuple(
            ProcessedToken(token.text, token.tag, candidates.get(i, ()))
            for i, token in enumerate(tagged)
        )
        done = time.perf_counter()

        return ProcessedQuery(
            raw=query,
            normalized=normalized,
            detected_script=detect_script(tagged),
            tokens=tokens,
            transliterations=_whole_queries(normalized, tokens, self.config.top_k),
            search_text=self._search_text(tokens),
            transliterator_ok=self._transliterator is not None or not positions,
            timings_ms={
                "normalize": (normalized_at - start) * 1000,
                "script_id": (tagged_at - normalized_at) * 1000,
                "transliterate": (done - tagged_at) * 1000,
            },
        )

    def _search_text(self, tokens: tuple[ProcessedToken, ...]) -> str:
        terms: list[str] = []
        for token in tokens:
            if token.tag is Tag.OTHER:
                continue
            keep_typed = not token.candidates or (
                token.tag is Tag.ENGLISH and self.config.english_policy is EnglishPolicy.BOTH
            )
            if keep_typed:
                terms.append(token.text)
            terms += token.candidates
        return " ".join(terms)


def _whole_queries(text: str, tokens: tuple[ProcessedToken, ...], k: int) -> tuple[str, ...]:
    """The n-th version uses each word's n-th candidate, or its last one if it has fewer."""
    versions: dict[str, None] = {}
    for n in range(min(k, max((len(t.candidates) for t in tokens), default=0))):
        parts, end = [], 0
        for token in tokens:
            start = text.index(token.text, end)
            parts.append(text[end:start])
            parts.append(
                token.candidates[min(n, len(token.candidates) - 1)]
                if token.candidates
                else token.text
            )
            end = start + len(token.text)
        versions["".join(parts) + text[end:]] = None
    return tuple(versions)


@cache
def default_processor() -> QueryProcessor:
    """One shared processor with the settings in configs/query.yaml."""
    return QueryProcessor()


def process(query: str) -> ProcessedQuery:
    return default_processor().process(query)
