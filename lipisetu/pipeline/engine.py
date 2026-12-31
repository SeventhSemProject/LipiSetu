"""The search engine behind the API: query processing, retrieval and answers in one place.

engine = build_engine(mock=True)
outcome = engine.search(SearchRequest(query="sagarmatha kati aglo cha"))
outcome.response      # SearchResponse, ready to return
outcome.timings_ms    # one entry per stage
"""

import logging
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Generic, TypeVar

import yaml
from pydantic import BaseModel, ConfigDict

from lipisetu.contracts import (
    AskRequest,
    AskResponse,
    Method,
    Passage,
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from lipisetu.pipeline.extractive import ExtractiveAnswerer, query_terms, snippet
from lipisetu.pipeline.interfaces import Answerer, Retriever
from lipisetu.pipeline.mock import MockRetriever
from lipisetu.query import ProcessedQuery, QueryProcessor
from lipisetu.query.config import ROOT
from lipisetu.text.romanize_display import to_roman

log = logging.getLogger(__name__)

# What to use when a method is not loaded, so the demo always answers.
FALLBACKS = {
    Method.C: (Method.A, Method.BM25),
    Method.B: (Method.DENSE, Method.A, Method.BM25),
    Method.A: (Method.BM25,),
    Method.DENSE: (Method.A, Method.BM25),
    Method.BM25: (),
}

ResponseT = TypeVar("ResponseT")


class AppConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passages: Path
    sample_passages: Path


@dataclass(frozen=True)
class Outcome(Generic[ResponseT]):
    response: ResponseT
    method_used: Method
    """Differs from the requested method only if that one is not loaded."""
    timings_ms: dict[str, float]


class Engine:
    def __init__(
        self,
        processor: QueryProcessor,
        retrievers: Mapping[Method, Retriever],
        passages: Mapping[str, Passage],
        answerer: Answerer,
    ) -> None:
        if not retrievers:
            raise ValueError("at least one retriever is needed")
        self.passages = passages
        self._processor = processor
        self._retrievers = retrievers
        self._answerer = answerer

    @property
    def methods(self) -> list[Method]:
        """Methods that are loaded."""
        return [m for m in Method if m in self._retrievers]

    def search(self, request: SearchRequest) -> Outcome[SearchResponse]:
        query, method, results, timings = self._retrieve(request)
        response = SearchResponse(
            detected_script=query.detected_script,
            normalized_query=query.normalized or request.query.strip(),
            transliterations=list(query.transliterations),
            results=results,
        )
        return Outcome(response, method, timings)

    def ask(self, request: AskRequest) -> Outcome[AskResponse]:
        query, method, results, timings = self._retrieve(request)
        passages = [self.passages[r.pid] for r in results]
        with _timed(timings, "generate"):
            try:
                answer = self._answerer.answer(query, passages)
            except Exception:
                log.exception("the answerer failed; using a sentence from the top passage")
                answer = ExtractiveAnswerer().answer(query, passages)
        response = AskResponse(
            answer=answer.text,
            answer_romanized=to_roman(answer.text),
            answer_type=answer.answer_type,
            citations=answer.citations,
            results=results,
        )
        return Outcome(response, method, timings)

    def _retrieve(
        self, request: SearchRequest
    ) -> tuple[ProcessedQuery, Method, list[SearchResult], dict[str, float]]:
        query = self._processor.process(request.query)
        timings = dict(query.timings_ms)
        method = self._available(request.method)
        with _timed(timings, "retrieve"):
            hits = self._retrievers[method].search(query, request.k)
        with _timed(timings, "snippets"):
            terms = query_terms(query)
            results = [
                SearchResult(
                    pid=hit.pid,
                    title=self.passages[hit.pid].title,
                    snippet=snippet(self.passages[hit.pid].text, terms),
                    score=hit.score,
                    rank=rank,
                )
                for rank, hit in enumerate(hits, start=1)
            ]
        return query, method, results, timings

    def _available(self, wanted: Method) -> Method:
        for method in (wanted, *FALLBACKS[wanted]):
            if method in self._retrievers:
                return method
        return self.methods[0]


@contextmanager
def _timed(timings: dict[str, float], stage: str) -> Iterator[None]:
    start = time.perf_counter()
    try:
        yield
    finally:
        timings[stage] = (time.perf_counter() - start) * 1000


def load_passages(path: Path) -> dict[str, Passage]:
    with path.open(encoding="utf-8") as lines:
        passages = (Passage.model_validate_json(line) for line in lines)
        return {p.pid: p for p in passages}


def build_mock_engine(passages: Mapping[str, Passage], processor: QueryProcessor) -> Engine:
    typed = MockRetriever(passages.values(), use_transliteration=False)
    transliterated = MockRetriever(passages.values(), use_transliteration=True)
    retrievers = {m: typed if m in (Method.BM25, Method.DENSE) else transliterated for m in Method}
    return Engine(processor, retrievers, passages, ExtractiveAnswerer())


def build_engine(mock: bool = False, config_path: Path = ROOT / "configs/app.yaml") -> Engine:
    """Load everything once at startup.

    mock=True needs only the sample passages. Otherwise it calls two functions from
    Shova and Manish: lipisetu.retrieval.load_retrievers() -> dict[Method, Retriever] and
    lipisetu.rag.load_answerer() -> Answerer.
    """
    config = AppConfig.model_validate(yaml.safe_load(config_path.read_text(encoding="utf-8")))
    processor = QueryProcessor()
    if mock:
        return build_mock_engine(load_passages(ROOT / config.sample_passages), processor)

    from lipisetu.rag import load_answerer
    from lipisetu.retrieval import load_retrievers

    return Engine(
        processor, load_retrievers(), load_passages(ROOT / config.passages), load_answerer()
    )
