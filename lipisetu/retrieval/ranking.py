"""Turn scores into ranked hits."""

from collections.abc import Iterable, Sequence

import numpy as np

from lipisetu.pipeline.interfaces import Hit


def top_hits(
    scores: np.ndarray, pids: Sequence[str], k: int, above: float | None = None
) -> list[Hit]:
    """The k best passages. Equal scores keep corpus order, so runs can be repeated exactly.

    above drops passages that do not score higher, such as those sharing no word with the query.
    """
    k = min(k, len(scores))
    if k == 0:
        return []
    # Everything that ties with the k-th score, so that the sort decides between them.
    threshold = np.partition(scores, -k)[-k]
    found = np.flatnonzero(scores >= threshold)
    if above is not None:
        found = found[scores[found] > above]
    order = found[np.lexsort((found, -scores[found]))][:k]
    return [Hit(pids[i], float(scores[i])) for i in order]


def reciprocal_rank_fusion(rankings: Iterable[Sequence[Hit]], k: int, rrf_k: int) -> list[Hit]:
    """Score each passage by the sum of 1 / (rrf_k + rank) over the rankings that contain it."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            scores[hit.pid] = scores.get(hit.pid, 0.0) + 1 / (rrf_k + rank)
    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return [Hit(pid, score) for pid, score in ordered[:k]]
