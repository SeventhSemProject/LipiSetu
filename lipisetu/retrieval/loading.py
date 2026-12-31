"""Build, load and combine the retrievers named in configs/retrieval.yaml."""

import logging
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

from lipisetu.contracts import Method
from lipisetu.pipeline.interfaces import Retriever
from lipisetu.query.config import ROOT
from lipisetu.retrieval.analyzers import fold_words
from lipisetu.retrieval.bm25 import BM25Index, BM25Retriever
from lipisetu.retrieval.config import RetrievalConfig, load_retrieval_config
from lipisetu.retrieval.corpus import Corpus, file_fingerprint, load_corpus
from lipisetu.retrieval.fusion import FusionRetriever

if TYPE_CHECKING:
    from lipisetu.retrieval.dense import DenseIndex

log = logging.getLogger(__name__)


class NotBuilt(RuntimeError):
    """An index is missing. Run `make index`."""


class Library:
    """The indexes for one passages file. Each index and model is loaded once, when first used."""

    def __init__(self, passages: Path, config: RetrievalConfig | None = None) -> None:
        self.config = config or load_retrieval_config()
        self._passages = passages
        self._bm25: dict[tuple[str, tuple[str, ...]], BM25Index] = {}
        self._dense: dict[str, DenseIndex] = {}
        self._folded: dict[tuple[str, ...], list[list[str]]] = {}

    @cached_property
    def fingerprint(self) -> str:
        return file_fingerprint(self._passages)

    @cached_property
    def corpus(self) -> Corpus:
        return load_corpus(self._passages)

    def _bm25_folder(self, analyzer: str) -> Path:
        c = self.config.bm25
        return self.config.index_dir / self.fingerprint / f"bm25-{analyzer}-{c.k1}-{c.b}"

    def _dense_folder(self, name: str) -> Path:
        from lipisetu.retrieval.dense import cache_folder

        settings = self.config.dense.models[name]
        return cache_folder(self.config.cache_dir, name, settings, self.fingerprint)

    def _words(self, skip: tuple[str, ...]) -> list[list[str]]:
        if skip not in self._folded:
            self._folded[skip] = [fold_words(text, skip) for text in self.corpus.texts]
        return self._folded[skip]

    def _index_words(self, analyzer: str, skip: tuple[str, ...] = ()) -> BM25Index:
        c = self.config.bm25
        return BM25Index.build(self.corpus.pids, self._words(skip), analyzer, c.k1, c.b, skip)

    def build_bm25(self, analyzer: str) -> bool:
        """Returns False if the index was already there."""
        folder = self._bm25_folder(analyzer)
        if (folder / "about.json").exists():
            return False
        self._index_words(analyzer).save(folder)
        return True

    def build_dense(self, name: str) -> bool:
        from lipisetu.retrieval.dense import Encoder, embed_corpus

        folder = self._dense_folder(name)
        if (folder / "vectors.npy").exists():
            return False
        dense = self.config.dense
        embed_corpus(Encoder(dense.models[name], dense.threads), self.corpus, folder)
        return True

    def bm25(self, analyzer: str, transliterated: bool, skip: tuple[str, ...] = ()) -> Retriever:
        key = (analyzer, skip)
        if key not in self._bm25:
            if skip:  # only for the ablation, so it is not kept on disk
                self._bm25[key] = self._index_words(analyzer, skip)
            else:
                folder = self._bm25_folder(analyzer)
                if not (folder / "about.json").exists():
                    raise NotBuilt(f"no {analyzer} BM25 index for {self._passages}")
                self._bm25[key] = BM25Index.load(folder)
        return BM25Retriever(self._bm25[key], transliterated)

    def dense(self, name: str, transliterated: bool = False) -> Retriever:
        from lipisetu.retrieval.dense import DenseIndex, DenseRetriever, Encoder

        if name not in self._dense:
            folder = self._dense_folder(name)
            if not (folder / "vectors.npy").exists():
                raise NotBuilt(f"no {name} vectors for {self._passages}")
            dense = self.config.dense
            self._dense[name] = DenseIndex.load(Encoder(dense.models[name], dense.threads), folder)
        return DenseRetriever(self._dense[name], transliterated)

    def fuse(self, *retrievers: Retriever) -> Retriever:
        return FusionRetriever(retrievers, self.config.fusion.rrf_k, self.config.fusion.depth)

    def method(self, method: Method) -> Retriever:
        """A method as the demo offers it."""
        analyzer, dense = self.config.bm25.default, self.config.dense
        if method is Method.BM25:
            return self.bm25(analyzer, transliterated=False)
        if method is Method.A:
            return self.bm25(analyzer, transliterated=True)
        if method is Method.DENSE:
            return self.dense(dense.default)
        if method is Method.B:
            if dense.method_b is None:
                raise NotBuilt("Method B has no fine-tuned model yet")
            return self.dense(dense.method_b)
        # Method C. Until B is ready its place is taken by the base model, which cannot read
        # Romanized Nepali, so that model gets the transliterated query.
        second = (
            self.dense(dense.method_b)
            if dense.method_b
            else self.dense(dense.default, transliterated=True)
        )
        return self.fuse(self.bm25(analyzer, transliterated=True), second)


def corpus_path() -> Path:
    """The passages the demo searches, from configs/app.yaml."""
    app = yaml.safe_load((ROOT / "configs/app.yaml").read_text(encoding="utf-8"))
    return ROOT / app["passages"]


def load_retrievers(
    passages: Path | None = None, config: RetrievalConfig | None = None
) -> dict[Method, Retriever]:
    """Every configured method that is ready. The engine replaces the others."""
    library = Library(passages or corpus_path(), config)
    ready: dict[Method, Retriever] = {}
    for method in library.config.methods:
        try:
            ready[method] = library.method(method)
        except (NotBuilt, ImportError, OSError) as exc:  # OSError: model not downloaded, offline
            log.warning("method %s is not available: %s", method, exc)
    if not ready:
        raise NotBuilt("no retriever could be loaded; run `make index`")
    return ready
