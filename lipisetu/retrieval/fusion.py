"""Reciprocal rank fusion of several retrievers. Method C is A and B with k = 60."""

from collections.abc import Sequence

from lipisetu.pipeline.interfaces import Hit, Retriever
from lipisetu.query import ProcessedQuery
from lipisetu.retrieval.ranking import reciprocal_rank_fusion


def prepare_all(retriever: Retriever, queries: Sequence[ProcessedQuery]) -> None:
    """Let a retriever work on many queries at once, if it can. Results stay the same."""
    if prepare := getattr(retriever, "prepare", None):
        prepare(queries)


class FusionRetriever:
    def __init__(self, retrievers: Sequence[Retriever], rrf_k: int, depth: int) -> None:
        self._retrievers = retrievers
        self._rrf_k = rrf_k
        self._depth = depth

    def prepare(self, queries: Sequence[ProcessedQuery]) -> None:
        for retriever in self._retrievers:
            prepare_all(retriever, queries)

    def search(self, query: ProcessedQuery, k: int) -> list[Hit]:
        depth = max(k, self._depth)
        rankings = [r.search(query, depth) for r in self._retrievers]
        return reciprocal_rank_fusion(rankings, k, self._rrf_k)
