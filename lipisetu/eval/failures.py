"""Error analysis (E5, RQ4), following docs/research/error_taxonomy.md.

python -m lipisetu.eval.failures sheet --systems A C      failed queries, for people to label
python -m lipisetu.eval.failures table                    after labelling: loss per spelling habit

A query failed if the Devanagari query of the same need finds a relevant passage in the top 10 and
this one does not. The sheet holds the needs that lost the most nDCG@10, up to --needs of them.
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np

from lipisetu.eval.metrics import (
    PRIMARY,
    QueryInfo,
    by_need,
    read_qrels,
    read_queries,
    read_run,
    score_queries,
)
from lipisetu.eval.run import QuerySet, query_set
from lipisetu.query import process

LABELS = (
    "VOWEL ASPIR RETRO SCHWA ENGLISH NAME NASAL DOUBLE SIBIL SPACE SHORT "
    "NOT_SPELLING JUDGING UNSURE"
)
KNOWN = frozenset(LABELS.split())
TO_FILL = ("main_label", "extra_labels", "wrong_word", "correct_word", "annotator", "note")
HUMAN_FORMS = ("rom_human", "codemix")


def failed_queries(
    values: dict[str, float], hits: dict[str, float], queries: list[QueryInfo], forms: tuple
) -> list[tuple[QueryInfo, float]]:
    """(query, nDCG@10 lost against Devanagari). hits is the reciprocal rank at 10."""
    dev_score = by_need(values, queries).get("dev", {})
    dev_hit = by_need(hits, queries).get("dev", {})
    return [
        (q, dev_score[q.need_id] - values[q.qid])
        for q in queries
        if q.form in forms
        and q.qid in values
        and dev_hit.get(q.need_id, 0) > 0
        and hits[q.qid] == 0
    ]


def sheet(files: QuerySet, systems: list[str], forms: tuple, needs: int, out: Path) -> None:
    queries, qrels = read_queries(files.queries), read_qrels(files.qrels)
    dev_text = {q.need_id: q.text for q in queries if q.form == "dev"}
    found, lost = [], defaultdict(float)
    for system in systems:
        scores = score_queries(read_run(files.runs / f"{system}.trec"), queries, qrels)
        for query, loss in failed_queries(scores[PRIMARY], scores["mrr@10"], queries, forms):
            found.append((query, system, loss))
            lost[query.need_id] = max(lost[query.need_id], loss)
    hardest = set(sorted(lost, key=lambda need: (-lost[need], need))[:needs])
    rows = []
    for query, system, loss in found:
        if query.need_id in hardest:
            versions = process(query.text).transliterations
            row = {"qid": query.qid, "method": system, "lost_ndcg": round(loss, 4)}
            row |= {"typed": query.text, "devanagari": dev_text[query.need_id]}
            row |= {"transliterated": versions[0] if versions else ""}
            rows.append(row | dict.fromkeys(TO_FILL, ""))
    if not rows:
        print("no failed queries")
        return
    rows.sort(key=lambda r: (r["qid"], r["method"]))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} failed queries of {len(hardest)} needs in {out}")


def loss_per_label(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    """A query counts once for its main label. `extra` counts how often a label was added."""
    main, extra = defaultdict(list), defaultdict(int)
    for row in rows:
        labels = [row["main_label"].strip(), *row["extra_labels"].replace(",", " ").split()]
        if unknown := set(labels) - KNOWN:
            raise ValueError(f"{row['qid']}: unknown or missing label {sorted(unknown)}")
        main[row["method"], labels[0]].append(float(row["lost_ndcg"]))
        for label in labels[1:]:
            extra[row["method"], label] += 1
    keys = sorted(set(main) | set(extra), key=lambda k: (k[0], -len(main.get(k, ())), k[1]))
    return [
        {
            "method": method,
            "label": label,
            "failed_queries": len(main.get((method, label), ())),
            "mean_lost_ndcg": round(float(np.mean(main[method, label])), 4)
            if (method, label) in main
            else "",
            "extra": extra.get((method, label), 0),
        }
        for method, label in keys
    ]


def table(source: Path, out: Path) -> None:
    with source.open(encoding="utf-8", newline="") as file:
        rows = loss_per_label(list(csv.DictReader(file, delimiter="\t")))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(out.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command", choices=("sheet", "table"))
    parser.add_argument("--set", choices=("benchmark", "dev"), default="benchmark")
    parser.add_argument("--systems", nargs="+", default=["A", "C"])
    parser.add_argument("--needs", type=int, default=50)
    parser.add_argument("--labels", type=Path, help="the labelled sheet, if not in the usual place")
    args = parser.parse_args()
    files = query_set(args.set)
    path = files.queries.parent / "error_labels.tsv"
    if args.command == "table":
        table(args.labels or path, files.results / "tables/e5_errors.csv")
    elif path.exists():
        # Someone may have started labelling.
        parser.error(f"{path} exists; move it away first")
    else:
        forms = HUMAN_FORMS if args.set == "benchmark" else ("rom_noisy",)
        sheet(files, args.systems, forms, args.needs, path)


if __name__ == "__main__":
    main()
