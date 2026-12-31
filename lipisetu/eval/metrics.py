"""Score runs with ranx, then average queries into one value per need."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from lipisetu.contracts import parse_qrel, parse_run_line

PRIMARY = "ndcg@10"
CONDENSED = "condensed_ndcg@10"
METRICS = (PRIMARY, "recall@100", "mrr@10", "judged@10", CONDENSED)
# The graded nDCG uses the grade itself as gain (0, 1, 2) and log2 discounts.
_RANX = (PRIMARY, "recall@100", "mrr@10")

Qrels = dict[str, dict[str, int]]
Run = dict[str, list[str]]
"""qid -> pids, best first."""


@dataclass(frozen=True)
class QueryInfo:
    qid: str
    need_id: str
    form: str
    writer_id: str | None
    text: str


def read_queries(path: Path) -> list[QueryInfo]:
    """Benchmark queries, or development queries, which have one more form (rom_noisy)."""
    import json

    rows = map(json.loads, path.read_text(encoding="utf-8").splitlines())
    return [
        QueryInfo(r["qid"], r["need_id"], str(r["form"]), r["writer_id"], r["text"]) for r in rows
    ]


def read_qrels(path: Path) -> Qrels:
    qrels: Qrels = defaultdict(dict)
    for line in path.read_text(encoding="utf-8").splitlines():
        row = parse_qrel(line)
        qrels[row.need_id][row.pid] = row.grade
    return dict(qrels)


def read_run(path: Path) -> Run:
    rows = defaultdict(list)
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            row = parse_run_line(line)
            rows[row.qid].append((row.rank, row.pid))
    return {qid: [pid for _, pid in sorted(found)] for qid, found in rows.items()}


def _ranx(run: Run, qrels: Mapping[str, Mapping[str, int]], metrics: Iterable[str]) -> dict:
    """metric -> qid -> value."""
    import ranx

    # Scores from ranks, so equal scores cannot change the order we recorded.
    scored = {q: {p: 1 / (i + 1) for i, p in enumerate(pids)} for q, pids in run.items() if pids}
    names = {m: m for m in metrics}
    result: dict[str, dict[str, float]] = {m: dict.fromkeys(qrels, 0.0) for m in names}
    if not scored:
        return result
    made = ranx.Run(scored)
    ranx.evaluate(
        ranx.Qrels({q: dict(qrels[q]) for q in scored}), made, list(names), make_comparable=False
    )
    for metric in names:
        result[metric] |= {q: float(v) for q, v in made.scores[metric].items()}
    return result


def score_queries(
    run: Run, queries: Iterable[QueryInfo], qrels: Qrels
) -> dict[str, dict[str, float]]:
    """metric -> qid -> value. Needs without a relevant passage are left out, for every run."""
    usable = [q for q in queries if any(grade > 0 for grade in qrels.get(q.need_id, {}).values())]
    judged = {q.qid: qrels[q.need_id] for q in usable}
    kept = {qid: run.get(qid, []) for qid in judged}
    values = _ranx(kept, judged, _RANX)
    condensed = {qid: [p for p in pids if p in judged[qid]] for qid, pids in kept.items()}
    values[CONDENSED] = _ranx(condensed, judged, [PRIMARY])[PRIMARY]
    values["judged@10"] = {
        qid: sum(p in judged[qid] for p in pids[:10]) / min(10, len(pids)) if pids else 0.0
        for qid, pids in kept.items()
    }
    return values


def by_need(values: Mapping[str, float], queries: Iterable[QueryInfo]) -> dict[str, dict]:
    """form -> need_id -> value. Several writers of the same form are averaged first, so a need
    counts once however many people wrote it."""
    grouped: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for query in queries:
        if query.qid in values:
            grouped[query.form][query.need_id].append(values[query.qid])
    return {
        form: {need: float(np.mean(found)) for need, found in needs.items()}
        for form, needs in grouped.items()
    }


def paired(*columns: Mapping[str, float]) -> list[np.ndarray]:
    """Arrays for the needs that every column has, in the same order."""
    shared = sorted(set.intersection(*(set(c) for c in columns)))
    return [np.array([column[need] for need in shared]) for column in columns]
