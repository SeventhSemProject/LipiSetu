"""Merge the top 10 of every run into judging tasks.

  build_pools.py --judges j1 j2 j3 --queries data/benchmark/queries.jsonl RUN.trec...

Writes data/benchmark/judging_tasks.tsv: judge_id, need_id, pid. The tasks do not say which
system found a passage.
"""

import argparse
from pathlib import Path

from lipisetu.contracts import Query
from lipisetu.contracts.trec import parse_run_line
from lipisetu.data.benchmark import judging_tasks, merge_pools

FOLDER = Path("data/benchmark")
SEED = 20270108


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--judges", nargs="+", required=True)
    parser.add_argument("--queries", type=Path, default=FOLDER / "queries.jsonl")
    parser.add_argument("--depth", type=int, default=10)
    parser.add_argument("--double-share", type=float, default=0.2)
    parser.add_argument("--out", type=Path, default=FOLDER / "judging_tasks.tsv")
    args = parser.parse_args()
    if len(args.judges) < 2:
        parser.error("double judging needs at least two judges")

    lines = args.queries.read_text(encoding="utf-8").splitlines()
    need_of = {q.qid: q.need_id for q in map(Query.model_validate_json, lines)}
    runs = []
    for path in args.runs:
        rows = map(parse_run_line, path.read_text(encoding="utf-8").splitlines())
        runs.append([(row.qid, row.pid, row.rank) for row in rows])
    pools = merge_pools(runs, need_of, args.depth)
    tasks = judging_tasks(pools, args.judges, args.double_share, SEED)
    with args.out.open("w", encoding="utf-8") as out:
        out.write("judge_id\tneed_id\tpid\n")
        out.writelines("\t".join(row) + "\n" for row in tasks)
    sizes = [len(pids) for pids in pools.values()]
    print(
        f"{len(runs)} runs, {len(pools)} needs, {sum(sizes)} passages to judge, {len(tasks)} tasks"
    )


if __name__ == "__main__":
    main()
