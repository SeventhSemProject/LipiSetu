"""Request and response bodies of POST /search and POST /ask."""

from enum import StrEnum

from pydantic import Field, model_validator

from lipisetu.contracts.base import Contract, Id, Text


class Method(StrEnum):
    """Retrieval methods the API accepts. Extra research runs are named in run files."""

    BM25 = "bm25"
    DENSE = "dense"
    A = "A"
    B = "B"
    C = "C"


class DetectedScript(StrEnum):
    DEVANAGARI = "devanagari"
    ROMANIZED = "romanized"
    ENGLISH = "english"
    MIXED = "mixed"
    UNKNOWN = "unknown"


class AnswerType(StrEnum):
    GENERATED = "generated"
    EXTRACTIVE = "extractive"


class SearchRequest(Contract):
    query: str = Field(min_length=1, max_length=512, pattern=r"\S")
    k: int = Field(default=10, ge=1, le=100)
    method: Method = Method.C


class AskRequest(SearchRequest):
    k: int = Field(default=5, ge=1, le=20)


class SearchResult(Contract):
    pid: Id
    title: Text
    snippet: Text
    score: float = Field(allow_inf_nan=False)
    rank: int = Field(ge=1)


def _check_ranks(results: list[SearchResult]) -> None:
    if [r.rank for r in results] != list(range(1, len(results) + 1)):
        raise ValueError("results must be ordered with ranks 1, 2, 3, ...")
    if len({r.pid for r in results}) != len(results):
        raise ValueError("results must not repeat a pid")


class SearchResponse(Contract):
    """transliterations holds whole-query Devanagari versions, best first.

    It is empty when nothing was transliterated.
    """

    detected_script: DetectedScript
    normalized_query: Text
    transliterations: list[Text]
    results: list[SearchResult]

    @model_validator(mode="after")
    def _ranks(self) -> "SearchResponse":
        _check_ranks(self.results)
        return self


class AskResponse(Contract):
    """answer is always Devanagari; answer_romanized is a rule-based copy of it."""

    answer: Text
    answer_romanized: Text
    answer_type: AnswerType
    citations: list[Id]
    results: list[SearchResult]

    @model_validator(mode="after")
    def _citations_are_results(self) -> "AskResponse":
        _check_ranks(self.results)
        missing = set(self.citations) - {r.pid for r in self.results}
        if missing:
            raise ValueError(f"citations not in results: {sorted(missing)}")
        return self
