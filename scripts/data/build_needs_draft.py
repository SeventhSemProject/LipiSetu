"""Turn data/benchmark/needs_draft.tsv into needs_draft.jsonl (the Need contract).

The TSV has one line per need: source pid, Nepali description, English description. The team
picks the final 100-150 needs from the drafts; those go into needs.jsonl.
"""

import json
from pathlib import Path

from lipisetu.contracts import Need
from lipisetu.text.normalize import normalize

FOLDER = Path("data/benchmark")
CORPUS = Path("data/corpus/passages.jsonl")


def main() -> None:
    rows = [
        line.split("\t")
        for line in (FOLDER / "needs_draft.tsv").read_text(encoding="utf-8").splitlines()
    ]
    pids = [row[0] for row in rows]
    if len(set(pids)) != len(pids):
        raise SystemExit("a source passage is used twice")
    with CORPUS.open(encoding="utf-8") as lines:
        known = {json.loads(line)["pid"] for line in lines}
    if missing := set(pids) - known:
        raise SystemExit(f"not in the corpus: {sorted(missing)}")
    topics = dict(
        line.split("\t")[:2]
        for line in CORPUS.with_name("passage_topics.tsv").open(encoding="utf-8")
    )
    needs = [
        Need(
            need_id=f"d{i:03d}",
            description_np=normalize(np),
            description_en=en.strip(),
            source_pid=pid,
            topic=topics[pid],
        )
        for i, (pid, np, en) in enumerate(rows, start=1)
    ]
    out = FOLDER / "needs_draft.jsonl"
    out.write_text("".join(n.model_dump_json() + "\n" for n in needs), encoding="utf-8")
    print(f"{len(needs)} drafts -> {out}")


if __name__ == "__main__":
    main()
