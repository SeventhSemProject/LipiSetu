"""What the engine expects from retrieval and RAG."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import NamedTuple, Protocol

from lipisetu.contracts import AnswerType, Passage
from lipisetu.query import ProcessedQuery


class Hit(NamedTuple):
    pid: str
    score: float


class Retriever(Protocol):
    def search(self, query: ProcessedQuery, k: int) -> list[Hit]:
        """Up to k passages, best first.

        Plain BM25 and dense retrievers read query.normalized. Method A reads
        query.search_text.
        """
        ...


@dataclass(frozen=True)
class Answer:
    text: str
    """Devanagari. [n] cites the n-th passage given to the answerer, starting at 1."""
    answer_type: AnswerType
    citations: list[str]
    """pids of the cited passages."""


class Answerer(Protocol):
    def answer(self, query: ProcessedQuery, passages: Sequence[Passage]) -> Answer: ...
