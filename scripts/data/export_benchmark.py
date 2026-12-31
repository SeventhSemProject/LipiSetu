"""Make the final benchmark files from what people wrote and judged.

  export_benchmark.py queries      add synthetic queries -> queries.jsonl
  export_benchmark.py qrels        merge judgements -> qrels.tsv, and print kappa

Input, from the annotation tool (data/benchmark/):
  human_queries.jsonl   the Query contract, source "human"
  judgements.tsv        judge_id, need_id, pid, grade, with a header
  settled.tsv           need_id, pid, grade, with a header: agreed grades after a disagreement
"""

import argparse
from collections import Counter
from pathlib import Path

from lipisetu.contracts import Need, Query
from lipisetu.contracts.trec import parse_qrel
from lipisetu.data.benchmark import WRITER_FORMS, cohen_kappa, final_grades, synthetic_queries

FOLDER = Path("data/benchmark")


def rows(path: Path) -> list[list[str]]:
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]


def export_queries() -> None:
    lines = (FOLDER / "human_queries.jsonl").read_text(encoding="utf-8").splitlines()
    human = [Query.model_validate_json(line) for line in lines]
    if any(q.source != "human" for q in human):
        raise SystemExit("human_queries.jsonl has a query that is not from a person")
    needs = {
        Need.model_validate_json(line).need_id
        for line in (FOLDER / "needs.jsonl").read_text(encoding="utf-8").splitlines()
    }
    if unknown := {q.need_id for q in human} - needs:
        raise SystemExit(f"queries for unknown needs: {sorted(unknown)}")
    written = Counter((q.need_id, str(q.form)) for q in human)
    missing = [
        (need, form)
        for need in sorted(needs)
        for form, wanted in Counter(WRITER_FORMS).items()
        if written[need, form] < wanted
    ]
    queries = human + synthetic_queries(human)
    text = "".join(q.model_dump_json() + "\n" for q in queries)
    (FOLDER / "queries.jsonl").write_text(text, encoding="utf-8")
    print(f"{len(queries)} queries:", dict(Counter(str(q.form) for q in queries)))
    if missing:
        print(f"{len(missing)} need/form pairs still lack a query, for example {missing[:5]}")


def export_qrels() -> None:
    judgements = [(j, n, p, int(g)) for j, n, p, g in rows(FOLDER / "judgements.tsv")]
    settled_path = FOLDER / "settled.tsv"
    settled = {(n, p): int(g) for n, p, g in rows(settled_path)} if settled_path.exists() else {}
    final, doubles, open_pairs = final_grades(judgements, settled)
    if open_pairs:
        for need_id, pid in open_pairs:
            print(f"{need_id}\t{pid}")
        raise SystemExit(f"{len(open_pairs)} disagreements to settle in {settled_path}")
    lines = [f"{need_id} 0 {pid} {grade}" for (need_id, pid), grade in final.items()]
    for line in lines:
        parse_qrel(line)
    (FOLDER / "qrels.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} judged pairs:", dict(sorted(Counter(final.values()).items())))
    kappa = cohen_kappa(doubles)
    print(f"{len(doubles)} judged twice, kappa", "undefined" if kappa is None else f"{kappa:.3f}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("queries", "qrels"))
    {"queries": export_queries, "qrels": export_qrels}[parser.parse_args().step]()


if __name__ == "__main__":
    main()
