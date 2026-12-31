"""Plan who writes which query. Run it once, when the team has chosen data/benchmark/needs.jsonl.

  assign_writers.py --writers w1 w2 w3 w4 w5

Writes data/benchmark/writer_plan.tsv: need_id, form, writer_id. Writer ids are pseudonyms; the
team keeps the list of names outside the repo.
"""

import argparse
from collections import Counter
from pathlib import Path

from lipisetu.contracts import Need
from lipisetu.data.benchmark import assign_writers

FOLDER = Path("data/benchmark")
SEED = 20270104


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--writers", nargs="+", required=True)
    parser.add_argument("--needs", type=Path, default=FOLDER / "needs.jsonl")
    parser.add_argument("--drafted-by", type=Path, help="TSV: need_id, writer_id (rewritten needs)")
    parser.add_argument("--out", type=Path, default=FOLDER / "writer_plan.tsv")
    args = parser.parse_args()

    lines = args.needs.read_text(encoding="utf-8").splitlines()
    need_ids = [Need.model_validate_json(line).need_id for line in lines]
    drafted_by = {}
    if args.drafted_by:
        rows = args.drafted_by.read_text(encoding="utf-8").splitlines()
        drafted_by = dict(row.split("\t") for row in rows)
    plan = assign_writers(need_ids, args.writers, drafted_by, SEED)
    with args.out.open("w", encoding="utf-8") as out:
        out.write("need_id\tform\twriter_id\n")
        out.writelines("\t".join(row) + "\n" for row in plan)
    counts = Counter((writer, form) for _, form, writer in plan)
    for writer in args.writers:
        print(writer, {form: counts[writer, form] for form in ("dev", "rom_human", "codemix")})


if __name__ == "__main__":
    main()
