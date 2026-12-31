"""Files in and out of the annotation tool. Formats: docs/data/BENCHMARK_PLAN.md."""

import os
from collections.abc import Iterable, Iterator
from pathlib import Path

from annotation.store import Store
from lipisetu.contracts import Need, Passage, Query, QueryForm
from lipisetu.contracts.records import SYNTHETIC_FORMS
from lipisetu.contracts.trec import Qrel
from lipisetu.data.benchmark import cohen_kappa, final_grades


def _table(path: Path, header: str) -> list[list[str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].split("\t") != header.split():
        raise ValueError(f"{path.name}: the first line must be: {header}")
    rows = [line.split("\t") for line in lines[1:]]
    if bad := [row for row in rows if len(row) != len(header.split())]:
        raise ValueError(f"{path.name}: wrong number of columns: {bad[0]}")
    return rows


def _passages(paths: Iterable[Path], wanted: set[str]) -> Iterator[Passage]:
    for path in paths:
        if path.exists():
            with path.open(encoding="utf-8") as lines:
                for passage in map(Passage.model_validate_json, lines):
                    if passage.pid in wanted:
                        wanted.discard(passage.pid)
                        yield passage


def load(store: Store, folder: Path, passage_files: Iterable[Path]) -> str:
    """Load needs.jsonl, and writer_plan.tsv and judging_tasks.tsv if they exist."""
    needs_path = folder / "needs.jsonl"
    if not needs_path.exists():
        raise ValueError("needs.jsonl does not exist yet: the team chooses the needs first")
    lines = needs_path.read_text(encoding="utf-8").splitlines()
    needs = {need.need_id: need.description_np for need in map(Need.model_validate_json, lines)}

    # Check everything before changing anything.
    plan, tasks, passages = None, None, []
    if (folder / "writer_plan.tsv").exists():
        plan = _table(folder / "writer_plan.tsv", "need_id form writer_id")
        if bad := {form for _, form, _ in plan} - set(QueryForm) | (
            {form for _, form, _ in plan} & set(SYNTHETIC_FORMS)
        ):
            raise ValueError(f"writer_plan.tsv: people do not write these forms: {sorted(bad)}")
        if unknown := {need for need, _, _ in plan} - set(needs):
            raise ValueError(f"writer_plan.tsv: unknown needs: {sorted(unknown)[:5]}")
    if (folder / "judging_tasks.tsv").exists():
        tasks = _table(folder / "judging_tasks.tsv", "judge_id need_id pid")
        if unknown := {need for _, need, _ in tasks} - set(needs):
            raise ValueError(f"judging_tasks.tsv: unknown needs: {sorted(unknown)[:5]}")
        missing = {pid for _, _, pid in tasks}
        passages = list(_passages(passage_files, missing))
        if missing:
            raise ValueError(f"judging_tasks.tsv: no text for passages: {sorted(missing)[:5]}")

    store.load_needs(needs.items())
    if plan is not None:
        store.load_writing(plan)
    if tasks is not None:
        store.load_passages((p.pid, p.title, p.text) for p in passages)
        store.load_judging(tasks)
    return f"{len(needs)} needs, {len(plan or [])} writing tasks, {len(tasks or [])} judging tasks"


def human_queries(store: Store) -> str:
    """human_queries.jsonl. scripts/data/export_benchmark.py adds the synthetic ones."""
    return "".join(
        Query(
            qid=f"{row['need_id']}-{row['form']}-{row['person_id']}",
            need_id=row["need_id"],
            form=row["form"],
            writer_id=row["person_id"],
            text=row["text"],
            source="human",
            created_at=row["created_at"],
        ).model_dump_json()
        + "\n"
        for row in store.queries()
    )


def judgements(store: Store) -> str:
    rows = "".join("\t".join(map(str, row)) + "\n" for row in store.judgements())
    return "judge_id\tneed_id\tpid\tgrade\n" + rows


def settled(store: Store) -> str:
    rows = "".join(f"{n}\t{p}\t{grade}\n" for (n, p), grade in store.settled().items())
    return "need_id\tpid\tgrade\n" + rows


def qrels(store: Store) -> str:
    """qrels.tsv for the pairs that have a final grade."""
    final, _, _ = final_grades(store.judgements(), store.settled())
    return "".join(
        Qrel(need_id=need_id, pid=pid, grade=grade).to_line() + "\n"
        for (need_id, pid), grade in final.items()
    )


EXPORTS = {
    "human_queries.jsonl": human_queries,
    "judgements.tsv": judgements,
    "settled.tsv": settled,
}


def export(store: Store, folder: Path) -> list[str]:
    """Write the files the benchmark scripts read. qrels.tsv is left to those scripts.

    With an empty database it writes nothing, so a demo on another computer cannot replace the
    real files with empty ones.
    """
    if not store.queries() and not store.judgements():
        return []
    folder.mkdir(parents=True, exist_ok=True)
    for name, make in EXPORTS.items():
        temporary = folder / f".{name}.tmp"
        temporary.write_text(make(store), encoding="utf-8")
        os.replace(temporary, folder / name)
    return list(EXPORTS)


def agreement(store: Store) -> dict:
    """Kappa on the first grades of pairs with two judges, and the open disagreements."""
    _, doubles, open_pairs = final_grades(store.judgements(), store.settled())
    return {
        "double_judged": len(doubles),
        "kappa": cohen_kappa(doubles),
        "open": [store.pair(need_id, pid) for need_id, pid in open_pairs],
    }
