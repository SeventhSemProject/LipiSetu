"""Roman word -> Devanagari candidates, with IndicXlit on CPU."""

import re
import threading
from collections.abc import Sequence
from typing import Protocol

from lipisetu.query.config import QueryConfig
from lipisetu.query.word_counts import WordCounts
from lipisetu.text import fold, normalize
from lipisetu.text.function_words import function_words

# The model returns this many candidates; re-ranking picks the best top_k of them.
_N_BEST = 5
_CACHE_SIZE = 50_000
_NOT_A_TO_Z = re.compile("[^a-z]")


Scored = tuple[str, float]


class TransliteratorUnavailable(RuntimeError):
    """The model could not be loaded. Method A is skipped and the demo keeps working."""


class Transliterator(Protocol):
    def candidates(self, words: Sequence[str], k: int) -> list[tuple[str, ...]]:
        """Up to k Devanagari spellings per word, best first."""
        ...


class IndicXlit:
    """IndicXlit through CTranslate2. Results are cached; safe to call from several threads."""

    def __init__(self, config: QueryConfig) -> None:
        self._beam_size = max(config.transliterator.beam_size, _N_BEST)
        self._weight = config.word_count_weight
        self._counts = WordCounts.load(config.word_counts) if config.word_counts.exists() else None
        self._cache: dict[str, tuple[str, ...]] = {}
        self._lock = threading.Lock()
        try:
            import ctranslate2
            from huggingface_hub import snapshot_download

            source = config.transliterator
            try:
                path = snapshot_download(
                    source.repo, revision=source.revision, local_files_only=True
                )
            except FileNotFoundError:
                path = snapshot_download(source.repo, revision=source.revision)
            self._model = ctranslate2.Translator(
                path, device="cpu", compute_type="int8", intra_threads=source.threads
            )
        except Exception as exc:  # offline, missing package or broken download
            raise TransliteratorUnavailable(f"cannot load IndicXlit: {exc}") from exc

    def candidates(self, words: Sequence[str], k: int) -> list[tuple[str, ...]]:
        keys = [_NOT_A_TO_Z.sub("", w.lower()) for w in words]
        fixed = function_words()
        with self._lock:
            missing = sorted({w for w in keys if w and w not in self._cache and w not in fixed})
            if missing:
                if len(self._cache) + len(missing) > _CACHE_SIZE:
                    self._cache.clear()
                    missing = sorted({w for w in keys if w and w not in fixed})
                self._cache.update(zip(missing, self._transliterate(missing), strict=True))
            return [(fixed.get(key) or self._cache[key])[:k] if key else () for key in keys]

    def _transliterate(self, words: list[str]) -> list[tuple[str, ...]]:
        return [rank(scored, self._counts, self._weight) for scored in self.decode(words)]

    def decode(self, words: Sequence[str]) -> list[list[Scored]]:
        """The model's own candidates and scores for lowercase a-z words."""
        outputs = self._model.translate_batch(
            [["__ne__", *word] for word in words],
            beam_size=self._beam_size,
            num_hypotheses=_N_BEST,
            return_scores=True,
            max_batch_size=64,
        )
        return [
            [
                (normalize("".join(chars)), score)
                for chars, score in zip(output.hypotheses, output.scores, strict=True)
            ]
            for output in outputs
        ]


def rank(scored: list[Scored], counts: WordCounts | None, weight: float) -> tuple[str, ...]:
    """Order candidates by model score plus weight x log-probability in our passages."""

    def total(candidate: Scored) -> float:
        text, score = candidate
        return score + (weight * counts.log_probability(text) if counts else 0.0)

    return _distinct([text for text, _ in sorted(scored, key=total, reverse=True)])


def _distinct(texts: Sequence[str]) -> tuple[str, ...]:
    """Drop empty texts and spellings that mean the same to search, keeping the order."""
    kept: dict[str, str] = {}
    for text in texts:
        if text:
            kept.setdefault(fold(text), text)
    return tuple(kept.values())
