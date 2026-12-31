"""Search every query with every system and write TREC runs.

python -m lipisetu.eval.run baselines                 the benchmark -> results/runs/
python -m lipisetu.eval.run methods                   methods and ablations
python -m lipisetu.eval.run all --set dev             the development set -> data/dev/runs/
python -m lipisetu.eval.run methods --only A C-base
"""

import argparse
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from lipisetu.contracts import RunLine
from lipisetu.eval.metrics import QueryInfo, read_queries
from lipisetu.eval.systems import System, systems
from lipisetu.query import ProcessedQuery, QueryProcessor, load_query_config
from lipisetu.query.config import ROOT
from lipisetu.retrieval.fusion import prepare_all
from lipisetu.retrieval.loading import Library, NotBuilt, corpus_path

DEPTH = 100
GROUPS = {
    "baselines": {"baselines"},
    "methods": {"methods", "ablations"},
    "all": {"baselines", "methods", "ablations"},
}


@dataclass(frozen=True)
class QuerySet:
    queries: Path
    qrels: Path
    passages: Path
    runs: Path
    results: Path
    """Folder for the tables."""


def query_set(name: str) -> QuerySet:
    if name == "dev":
        folder = ROOT / "data/dev"
        return QuerySet(
            folder / "queries.jsonl",
            folder / "qrels.tsv",
            folder / "passages.jsonl",
            folder / "runs",
            ROOT / "results/dev",
        )
    folder = ROOT / "data/benchmark"
    return QuerySet(
        folder / "queries.jsonl",
        folder / "qrels.tsv",
        corpus_path(),
        ROOT / "results/runs",
        ROOT / "results",
    )


class Runner:
    def __init__(self, library: Library, queries: list[QueryInfo]) -> None:
        self._library = library
        self._queries = queries
        self._processed: dict[tuple, dict[str, ProcessedQuery]] = {}

    def _process(self, changes: dict[str, object]) -> dict[str, ProcessedQuery]:
        key = tuple(sorted(changes.items()))
        if key not in self._processed:
            processor = QueryProcessor(load_query_config(**changes))
            done = {q.qid: processor.process(q.text) for q in self._queries}
            # The engine falls back to the typed word. A result table must not.
            if not all(p.transliterator_ok for p in done.values()):
                raise RuntimeError("the transliteration model is missing; Method A cannot be run")
            self._processed[key] = done
        return self._processed[key]

    def run(self, system: System, path: Path) -> float:
        """Write the run. Returns the mean search time in milliseconds, without query processing
        and query encoding."""
        retriever = system.build(self._library)
        processed = self._process(system.query)
        prepare_all(retriever, list(processed.values()))
        lines = []
        start = time.perf_counter()
        for query in self._queries:
            for rank, hit in enumerate(retriever.search(processed[query.qid], DEPTH), start=1):
                row = RunLine(
                    qid=query.qid, pid=hit.pid, rank=rank, score=hit.score, run_name=system.name
                )
                lines.append(row.to_line() + "\n")
        seconds = time.perf_counter() - start
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(lines), encoding="utf-8")
        return seconds * 1000 / len(self._queries)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("--set", choices=("benchmark", "dev"), default="benchmark")
    parser.add_argument("--only", nargs="+", metavar="SYSTEM")
    args = parser.parse_args()

    files = query_set(args.set)
    if not files.queries.exists():
        if args.set == "dev":
            print("no development set: run python -m lipisetu.eval.dev_set", file=sys.stderr)
        else:
            print(
                f"{files.queries.relative_to(ROOT)} does not exist yet. People write the test "
                "queries first; see docs/data/BENCHMARK_PLAN.md.",
                file=sys.stderr,
            )
        return 2
    library = Library(files.passages)
    runner = Runner(library, read_queries(files.queries))
    chosen = [s for s in systems(library) if s.group in GROUPS[args.group]]
    if args.only:
        unknown = set(args.only) - {s.name for s in chosen}
        if unknown:
            parser.error(f"unknown systems: {sorted(unknown)}")
        chosen = [s for s in chosen if s.name in args.only]
    failed = 0
    for system in chosen:
        try:
            ms = runner.run(system, files.runs / f"{system.name}.trec")
        except (NotBuilt, ImportError) as exc:
            print(f"SKIPPED {system.name}: {exc}", file=sys.stderr)
            failed += 1
            continue
        print(f"{system.name}: {ms:.0f} ms per query, without encoding", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
