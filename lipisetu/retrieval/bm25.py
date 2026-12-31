"""BM25 over one analyzer. The same index serves plain BM25 and Method A."""

import json
from collections.abc import Collection
from pathlib import Path

import bm25s

from lipisetu.pipeline.interfaces import Hit
from lipisetu.query import ProcessedQuery
from lipisetu.retrieval.analyzers import ANALYZERS, fold_words
from lipisetu.retrieval.corpus import read_pids, write_pids
from lipisetu.retrieval.ranking import top_hits


class BM25Index:
    def __init__(
        self, model: bm25s.BM25, pids: list[str], analyzer: str, skip: Collection[str] = ()
    ) -> None:
        self._model = model
        self._pids = pids
        self.analyzer = analyzer
        self._skip = tuple(skip)

    @classmethod
    def build(
        cls,
        pids: list[str],
        words: list[list[str]],
        analyzer: str,
        k1: float,
        b: float,
        skip: Collection[str] = (),
    ) -> "BM25Index":
        """words holds fold_words(text, skip) of each passage, so that analyzers can share it."""
        model = bm25s.BM25(k1=k1, b=b)
        model.index([ANALYZERS[analyzer](w) for w in words], show_progress=False)
        return cls(model, pids, analyzer, skip)

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self._model.save(folder, show_progress=False)
        write_pids(folder, self._pids)
        # Written last: a folder without it is an unfinished build.
        about = {"analyzer": self.analyzer, "skip": self._skip}
        (folder / "about.json").write_text(json.dumps(about) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, folder: Path) -> "BM25Index":
        about = json.loads((folder / "about.json").read_text(encoding="utf-8"))
        model = bm25s.BM25.load(folder, show_progress=False)
        return cls(model, read_pids(folder), about["analyzer"], about["skip"])

    def search_text(self, text: str, k: int) -> list[Hit]:
        known = self._model.vocab_dict
        words = fold_words(text, self._skip)
        terms = [t for t in ANALYZERS[self.analyzer](words) if t in known]
        if not terms:
            return []
        return top_hits(self._model.get_scores(terms), self._pids, k, above=0.0)


class BM25Retriever:
    """transliterated=False is plain BM25 on the query as typed. True is Method A."""

    def __init__(self, index: BM25Index, transliterated: bool) -> None:
        self._index = index
        self._transliterated = transliterated

    def search(self, query: ProcessedQuery, k: int) -> list[Hit]:
        text = query.search_text if self._transliterated else query.normalized
        return self._index.search_text(text, k)
