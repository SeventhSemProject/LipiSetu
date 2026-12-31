"""Compare answer generators on 20 development questions. People score the answers.

python -m lipisetu.rag.bakeoff answer qwen3-4b      ask one generator (its server must be running)
python -m lipisetu.rag.bakeoff speed                time per answer, without quality scores
python -m lipisetu.rag.bakeoff sheet                make the scoring sheet, without model names
python -m lipisetu.rag.bakeoff summary              after scoring: write the table

Every generator gets the same questions and the same five passages. Two people each fill in a copy
of the sheet (sheet_<initials>.tsv) with 1 to 3 for:
  grounded  uses only the passages
  nepali    correct and natural Nepali
  cited     cites the right passage
"""

import argparse
import csv
import json
import random
import time

import numpy as np

from lipisetu.contracts import Passage
from lipisetu.eval.metrics import read_queries, read_run
from lipisetu.query import process
from lipisetu.query.config import ROOT
from lipisetu.rag.answerer import Rejected, parse_reply
from lipisetu.rag.client import ChatClient
from lipisetu.rag.config import load_rag_config
from lipisetu.rag.prompt import build_messages

DEV = ROOT / "data/dev"
RUN = DEV / "runs/C-translit.trec"
OUT = ROOT / "results/bakeoff"
TABLE = ROOT / "results/tables/generator_bakeoff.csv"
QUESTIONS = 20
SEED = 20270109
SCORES = ("grounded", "nepali", "cited")
PATIENCE = 300.0  # seconds; slow answers are kept, and their time is reported


def questions() -> list[tuple[str, str, list[Passage]]]:
    """(qid, question, top passages). The same for every generator."""
    with (DEV / "passages.jsonl").open(encoding="utf-8") as lines:
        texts = {row["pid"]: row["text"] for row in map(json.loads, lines)}
    run = read_run(RUN)
    asked = [q for q in read_queries(DEV / "queries.jsonl") if q.form == "dev"]
    chosen = random.Random(SEED).sample(asked, QUESTIONS)
    top_k = load_rag_config().top_k

    def passage(pid: str) -> Passage:
        # The development passages have no title or link.
        return Passage(
            pid=pid,
            title="अनुच्छेद",
            text=texts[pid],
            url="https://example.org",
            wiki_revid=1,
            n_words=len(texts[pid].split()),
        )

    return [(q.qid, q.text, [passage(p) for p in run[q.qid][:top_k]]) for q in chosen]


def verdict(row: dict) -> str:
    """What the demo would do with this reply, apart from the time limit."""
    try:
        parsed = parse_reply(row["reply"], row["pids"])
    except Rejected as exc:
        return f"rejected: {exc}"
    return "answer" if parsed.citations else "not found"


def answer(name: str, device: str) -> None:
    config = load_rag_config()
    client = ChatClient(config.generators[name], PATIENCE, config.max_answer_tokens)
    rows = []
    for qid, text, passages in questions():
        messages = build_messages(process(text), passages, config.max_passage_chars)
        start = time.perf_counter()
        reply = client.complete(messages)
        seconds = time.perf_counter() - start
        rows.append(
            {
                "generator": name,
                "device": device,
                "qid": qid,
                "question": text,
                "pids": [p.pid for p in passages],
                "passages": [p.text for p in passages],
                "reply": reply,
                "seconds": round(seconds, 2),
            }
        )
        print(f"{qid}: {seconds:.1f} s, {verdict(rows[-1])}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(row, ensure_ascii=False) + "\n" for row in rows]
    (OUT / f"answers_{name}_{device}.jsonl").write_text("".join(lines), encoding="utf-8")
    times = [row["seconds"] for row in rows]
    late = sum(t > config.timeout_seconds for t in times)
    print(
        f"median {np.median(times):.1f} s, {late}/{len(rows)} over {config.timeout_seconds:.0f} s"
    )


def _answers() -> list[dict]:
    """One set of answers per generator, whatever device was used."""
    found: dict[tuple[str, str], dict] = {}
    for path in sorted(OUT.glob("answers_*.jsonl")):
        for row in map(json.loads, path.read_text(encoding="utf-8").splitlines()):
            found.setdefault((row["qid"], row["generator"]), row)
    return [found[key] for key in sorted(found)]


def sheet() -> None:
    rows = _answers()
    random.Random(SEED).shuffle(rows)
    rows.sort(key=lambda r: r["qid"])  # stable: the generators stay shuffled within a question
    with (OUT / "sheet.tsv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(["answer_id", "question", "passages", "answer", *SCORES])
        for number, row in enumerate(rows, start=1):
            passages = " ".join(f"[{i}] {p}" for i, p in enumerate(row["passages"], 1))
            cells = [row["question"], passages, row["reply"]]
            writer.writerow([number, *(" ".join(c.split()) for c in cells), "", "", ""])
    key = {number: row["generator"] for number, row in enumerate(rows, start=1)}
    (OUT / "key.json").write_text(json.dumps(key, indent=1) + "\n", encoding="utf-8")
    print(f"{len(rows)} answers in {OUT / 'sheet.tsv'}. Scorers must not open key.json.")


def speed() -> None:
    """Time and usable replies. Needs no scores, and says nothing about quality."""
    report, limit = {}, load_rag_config().timeout_seconds
    for path in sorted(OUT.glob("answers_*.jsonl")):
        rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
        times = [row["seconds"] for row in rows]
        verdicts = [verdict(row).split(":")[0] for row in rows]
        report[path.stem.removeprefix("answers_")] = {
            "questions": len(rows),
            "median_seconds": round(float(np.median(times)), 1),
            "max_seconds": round(max(times), 1),
            f"within_{limit:.0f}_s": sum(t <= limit for t in times),
        } | {v.replace(" ", "_"): verdicts.count(v) for v in ("answer", "not found", "rejected")}
    text = json.dumps(report, indent=2) + "\n"
    (ROOT / "results/components/generator_speed.json").write_text(text, encoding="utf-8")
    print(text)


def summary() -> None:
    sheets = sorted(OUT.glob("sheet_*.tsv"))
    if len(sheets) < 2:
        raise SystemExit("two people must score: save their copies as sheet_<initials>.tsv")
    key = json.loads((OUT / "key.json").read_text(encoding="utf-8"))
    given: dict[str, dict[str, list[int]]] = {}
    for path in sheets:
        with path.open(encoding="utf-8", newline="") as file:
            for row in csv.DictReader(file, delimiter="\t"):
                for name in SCORES:
                    score = int(row[name])
                    if score not in (1, 2, 3):
                        raise SystemExit(
                            f"{path.name}, answer {row['answer_id']}: {name} is {score}"
                        )
                    given.setdefault(key[row["answer_id"]], {}).setdefault(name, []).append(score)
    answers = [json.loads(x) for p in OUT.glob("answers_*.jsonl") for x in p.open(encoding="utf-8")]
    rows = []
    for generator, scores in sorted(given.items()):
        row = {"generator": generator, "scorers": len(sheets)}
        row |= {name: round(float(np.mean(scores[name])), 2) for name in SCORES}
        for device in ("cpu", "gpu"):
            mine = [a for a in answers if (a["generator"], a["device"]) == (generator, device)]
            times = [a["seconds"] for a in mine]
            row[f"median_seconds_{device}"] = round(float(np.median(times)), 1) if times else ""
        mine = [a for a in _answers() if a["generator"] == generator]
        verdicts = [verdict(a).split(":")[0] for a in mine]
        row |= {v.replace(" ", "_"): verdicts.count(v) for v in ("answer", "not found", "rejected")}
        rows.append(row)
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    with TABLE.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(TABLE.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("answer")
    ask.add_argument("generator", choices=load_rag_config().generators)
    ask.add_argument("--device", choices=("cpu", "gpu"), default="cpu")
    commands.add_parser("speed")
    commands.add_parser("sheet")
    commands.add_parser("summary")
    args = parser.parse_args()
    if args.command == "answer":
        answer(args.generator, args.device)
    else:
        {"speed": speed, "sheet": sheet, "summary": summary}[args.command]()


if __name__ == "__main__":
    main()
