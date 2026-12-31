"""Score the runs and write the result tables (E1 to E4).

python -m lipisetu.eval.report              results/runs/ -> results/tables/
python -m lipisetu.eval.report --set dev    data/dev/runs/ -> results/dev/tables/

Tables, each as .csv and .md:
  scores       every system and form, all measures, with 95% intervals
  e1_gap       RQ1: score lost on each form compared with Devanagari
  e2_proxy     RQ2: gap from machine romanization minus gap from human queries
  e2_tau       RQ2: do both kinds of query rank the systems the same way? (descriptive)
  e2_writers   RQ2: scores per writer
  e3_recovery  RQ3: how much of the gap each method closes, and its cost on Devanagari
  e4_ablation  RQ3: Method A with one setting changed
  per_need     nDCG@10 of every need, for the error analysis
"""

import argparse
import csv
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from lipisetu.eval.metrics import (
    METRICS,
    PRIMARY,
    by_need,
    paired,
    read_qrels,
    read_queries,
    read_run,
    score_queries,
)
from lipisetu.eval.run import query_set
from lipisetu.eval.stats import bootstrap_ci, holm, kendall_tau, paired_randomization
from lipisetu.eval.systems import systems
from lipisetu.query.config import ROOT
from lipisetu.retrieval.loading import Library

FORMS = ("dev", "rom_human", "codemix", "rom_itrans", "rom_uroman", "rom_noisy")
HUMAN_ROMAN = "rom_human"
SYNTHETIC = ("rom_itrans", "rom_uroman")
NOT_RUN = "n/a"

Row = dict[str, object]
Scores = dict[str, dict[str, dict[str, dict[str, float]]]]
"""metric -> system -> form -> need_id -> value"""


def _round(value: float) -> object:
    return round(value, 4) if np.isfinite(value) else NOT_RUN


def _with_ci(name: str, value: float, ci: tuple[float, float]) -> Row:
    return {name: _round(value), "ci_low": _round(ci[0]), "ci_high": _round(ci[1])}


def _add_holm(rows: list[Row], key: Sequence[str]) -> None:
    """Correct all p-values of one table together: it is one experiment."""
    adjusted = holm({str([r[k] for k in key]): float(r["p"]) for r in rows})
    for row in rows:
        row["p_holm"] = _round(adjusted[str([row[k] for k in key])])
        row["p"] = _round(float(row["p"]))


def score_table(scores: Scores) -> list[Row]:
    rows = []
    for system, forms in scores[PRIMARY].items():
        for form in (f for f in FORMS if f in forms):
            values = np.array(list(forms[form].values()))
            row = {"system": system, "form": form, "needs": len(values)}
            row |= _with_ci(PRIMARY, values.mean(), bootstrap_ci([values]))
            for metric in METRICS[1:]:
                row[metric] = _round(np.mean(list(scores[metric][system][form].values())))
            rows.append(row)
    return rows


def gap_table(ndcg: dict, names: Sequence[str]) -> list[Row]:
    """G = M(dev) - M(form). Positive means the form scores lower than Devanagari."""
    rows = []
    for system in names:
        for form in (f for f in FORMS[1:] if f in ndcg[system]):
            dev, other = paired(ndcg[system]["dev"], ndcg[system][form])
            row = {"system": system, "form": form, "needs": len(dev)}
            row |= {"dev": _round(dev.mean()), "score": _round(other.mean())}
            row |= _with_ci("gap", dev.mean() - other.mean(), bootstrap_ci([dev - other]))
            rows.append(row | {"p": paired_randomization(dev, other)})
    _add_holm(rows, ("system", "form"))
    return rows


def proxy_table(ndcg: dict) -> list[Row]:
    """G(synthetic) - G(human). Positive means machine romanization overstates the gap."""
    rows = []
    for system, forms in ndcg.items():
        for form in SYNTHETIC:
            if HUMAN_ROMAN not in forms or form not in forms:
                continue
            dev, human, machine = paired(forms["dev"], forms[HUMAN_ROMAN], forms[form])
            row = {"system": system, "synthetic_form": form, "needs": len(dev)}
            row["gap_synthetic"] = _round((dev - machine).mean())
            row["gap_human"] = _round((dev - human).mean())
            row |= _with_ci(
                "delta_proxy", (human - machine).mean(), bootstrap_ci([human - machine])
            )
            rows.append(row | {"p": paired_randomization(human, machine)})
    if rows:
        _add_holm(rows, ("system", "synthetic_form"))
    return rows


def tau_table(ndcg: dict) -> list[Row]:
    rows = []
    for form in SYNTHETIC:
        both = [f for f in ndcg.values() if HUMAN_ROMAN in f and form in f]
        if len(both) < 3:
            continue
        human = [np.mean(list(f[HUMAN_ROMAN].values())) for f in both]
        machine = [np.mean(list(f[form].values())) for f in both]
        tau = _round(kendall_tau(human, machine))
        rows.append({"synthetic_form": form, "systems": len(both), "kendall_tau": tau})
    return rows


def writer_table(values: dict, queries: Sequence, names: Sequence[str]) -> list[Row]:
    """Writers wrote for different needs, so their means are not a fair comparison of writers.
    spread is the usual difference between two writers on the same need."""
    written = [q for q in queries if q.form == HUMAN_ROMAN]
    rows = []
    for system in names:
        per_need: dict[str, list[float]] = {}
        per_writer: dict[str, list[float]] = {}
        for q in written:
            if q.qid in values[system]:
                per_need.setdefault(q.need_id, []).append(values[system][q.qid])
                per_writer.setdefault(str(q.writer_id), []).append(values[system][q.qid])
        spread = [max(v) - min(v) for v in per_need.values() if len(v) > 1]
        for writer, found in sorted(per_writer.items()):
            row = {"system": system, "writer": writer, "queries": len(found)}
            row[PRIMARY] = _round(float(np.mean(found)))
            row["spread_same_need"] = _round(float(np.mean(spread))) if spread else NOT_RUN
            rows.append(row)
    return rows


def recovery_table(ndcg: dict, methods: Sequence[str], baselines: Sequence[str]) -> list[Row]:
    """(M(method, form) - M(baseline, form)) / G(baseline, form), next to the change on dev."""

    def recovery(dev, base, new):
        with np.errstate(divide="ignore", invalid="ignore"):
            return (new - base) / (dev - base)

    rows = []
    for baseline in baselines:
        for method in methods:
            for form in (f for f in FORMS if f in ndcg[method] and f in ndcg[baseline]):
                dev, base, new = paired(
                    ndcg[baseline]["dev"], ndcg[baseline][form], ndcg[method][form]
                )
                gap = dev.mean() - base.mean()
                row = {"method": method, "baseline": baseline, "form": form, "needs": len(dev)}
                row |= {"baseline_score": _round(base.mean()), "method_score": _round(new.mean())}
                row |= _with_ci("change", new.mean() - base.mean(), bootstrap_ci([new - base]))
                row["p"] = paired_randomization(new, base)
                # Without a clear gap there is nothing to recover, and the ratio is meaningless.
                clear = form != "dev" and bootstrap_ci([dev - base])[0] > 0
                low, high = bootstrap_ci([dev, base, new], recovery) if clear else (np.nan, np.nan)
                row["recovery"] = (
                    _round(recovery(dev.mean(), base.mean(), new.mean())) if clear else NOT_RUN
                )
                row |= {
                    "recovery_low": _round(low),
                    "recovery_high": _round(high),
                    "gap": _round(gap),
                }
                rows.append(row)
    _add_holm(rows, ("method", "baseline", "form"))
    return rows


def ablation_table(ndcg: dict, names: Sequence[str]) -> list[Row]:
    rows = []
    for name in names:
        for form in (f for f in FORMS if f in ndcg[name] and f in ndcg["A"]):
            usual, changed = paired(ndcg["A"][form], ndcg[name][form])
            row = {"system": name, "form": form, "needs": len(usual), "A": _round(usual.mean())}
            row |= {"score": _round(changed.mean())}
            row |= _with_ci("change", (changed - usual).mean(), bootstrap_ci([changed - usual]))
            rows.append(row | {"p": paired_randomization(changed, usual)})
    if rows:
        _add_holm(rows, ("system", "form"))
    return rows


def need_table(ndcg: dict) -> list[Row]:
    return [
        {"need_id": need, "form": form, "system": system, PRIMARY: _round(value)}
        for system, forms in ndcg.items()
        for form, needs in forms.items()
        for need, value in sorted(needs.items())
    ]


def write_table(folder: Path, name: str, rows: list[Row], note: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if name == "per_need":
        return
    lines = [
        f"# {name}",
        "",
        note,
        "",
        "| " + " | ".join(fields) + " |",
        "|---" * len(fields) + "|",
    ]
    lines += ["| " + " | ".join(str(row[f]) for f in fields) + " |" for row in rows]
    (folder / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--set", choices=("benchmark", "dev"), default="benchmark")
    args = parser.parse_args()
    files = query_set(args.set)
    missing = [p for p in (files.queries, files.qrels) if not p.exists()]
    runs = {p.stem: p for p in files.runs.glob("*.trec")}
    if missing or not runs:
        what = ", ".join(str(p.relative_to(ROOT)) for p in missing) or "runs"
        print(f"cannot score yet, missing: {what}", file=sys.stderr)
        return 2

    queries, qrels = read_queries(files.queries), read_qrels(files.qrels)
    groups: dict[str, list[str]] = {"baselines": [], "methods": [], "ablations": []}
    for system in systems(Library(files.passages)):
        if system.name in runs:
            groups[system.group].append(system.name)
    names = [name for group in groups.values() for name in group]
    if unknown := sorted(set(runs) - set(names)):
        print(f"ignored runs that no system explains: {unknown}", file=sys.stderr)
    values = {name: score_queries(read_run(runs[name]), queries, qrels) for name in names}
    scores: Scores = {m: {n: by_need(values[n][m], queries) for n in names} for m in METRICS}
    ndcg = scores[PRIMARY]

    main_systems = groups["baselines"] + groups["methods"]
    kind = (
        "Development set: machine-translated questions and machine-romanized queries. "
        "For choosing settings only. These are not benchmark results."
        if args.set == "dev"
        else "LipiSetu-Bench v0."
    )
    tables = {
        "scores": score_table(scores),
        "e1_gap": gap_table(ndcg, groups["baselines"]),
        "e2_proxy": proxy_table(ndcg),
        "e2_tau": tau_table(ndcg),
        "e2_writers": writer_table({n: values[n][PRIMARY] for n in names}, queries, main_systems),
        "e3_recovery": recovery_table(ndcg, groups["methods"], groups["baselines"]),
        "e4_ablation": ablation_table(ndcg, groups["ablations"]) if "A" in ndcg else [],
        "per_need": need_table(ndcg),
    }
    for name, rows in tables.items():
        if rows:
            write_table(files.results / "tables", name, rows, kind)
            print(f"{name}: {len(rows)} rows")
        else:
            print(f"{name}: not possible with these runs and queries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
