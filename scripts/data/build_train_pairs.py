"""Build the Method B training pairs.

Sources: Nepali SQuAD (questions and contexts) and Wikipedia titles with the first passage of
their article. Articles used by the benchmark needs are left out. Writes:
  data/train/train_pairs.jsonl      the TrainPair contract
  data/train/train_passages.jsonl   {"pid", "text"} for every pos_pid
"""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

from lipisetu.contracts import TrainPair
from lipisetu.data.noise import NoiseGenerator
from lipisetu.data.training import FORMS, is_clean_context, is_clean_question, make_query
from lipisetu.text.normalize import normalize

SQUAD = Path("data/raw/nepali_squad/train.parquet")
CORPUS = Path("data/corpus/passages.jsonl")
BENCHMARK = Path("data/benchmark")
OUT = Path("data/train")
SEED = 20261230


def benchmark_articles() -> set[str]:
    """Page ids behind every need, chosen or only drafted, and every judged passage."""
    pids = set()
    for name in ("needs.jsonl", "needs_draft.jsonl"):
        path = BENCHMARK / name
        if path.exists():
            with path.open(encoding="utf-8") as lines:
                pids |= {json.loads(line)["source_pid"] for line in lines}
    qrels = BENCHMARK / "qrels.tsv"
    if qrels.exists():
        pids |= {line.split()[2] for line in qrels.read_text(encoding="utf-8").splitlines()}
    return {pid.rsplit("-", 1)[0] for pid in pids}


def squad_pairs(per_context: int, rng: random.Random, dropped: Counter):
    for i, row in enumerate(pq.read_table(SQUAD).to_pylist()):
        context = normalize(row["context"])
        if not is_clean_context(context):
            dropped["squad_contexts"] += 1
            continue
        questions = list(dict.fromkeys(normalize(qa["question"]) for qa in row["qas"]))
        clean = [q for q in questions if is_clean_question(q)]
        dropped["squad_questions"] += len(questions) - len(clean)
        for question in rng.sample(clean, min(per_context, len(clean))):
            yield question, f"squad{i}", context, "nepali_squad"


def title_pairs(limit: int, blocked: set[str], rng: random.Random, dropped: Counter):
    adult = {
        line.split("\t")[0]
        for line in CORPUS.with_name("passage_topics.tsv").open(encoding="utf-8")
        if line.rstrip().endswith("\t1")
    }
    leads = []
    with CORPUS.open(encoding="utf-8") as lines:
        for line in lines:
            p = json.loads(line)
            page, number = p["pid"].rsplit("-", 1)
            if number != "0" or p["pid"] in adult:
                continue
            if page in blocked:
                dropped["benchmark_articles"] += 1
                continue
            leads.append((p["title"], p["pid"], p["text"], "wiki_title"))
    yield from rng.sample(leads, min(limit, len(leads)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-context", type=int, default=2, help="questions per SQuAD context")
    parser.add_argument("--titles", type=int, default=8000, help="Wikipedia title pairs")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    rng = random.Random(SEED)
    dropped: Counter[str] = Counter()
    rows = [
        *squad_pairs(args.per_context, rng, dropped),
        *title_pairs(args.titles, benchmark_articles(), rng, dropped),
    ]
    seen: set[str] = set()
    unique = [r for r in rows if not (r[0] in seen or seen.add(r[0]))]
    dropped["repeated_queries"] = len(rows) - len(unique)
    rng.shuffle(unique)

    noise = NoiseGenerator.from_config()
    forms, ops, origins = Counter(), Counter(), Counter()
    passages: dict[str, str] = {}
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "train_pairs.jsonl").open("w", encoding="utf-8") as out:
        for i, (text, pid, passage, origin) in enumerate(unique):
            form = FORMS[i % len(FORMS)]
            query, noise_ops = make_query(text, form, noise)
            pair = TrainPair(
                query=query, pos_pid=pid, form=form, noise_ops=noise_ops, origin=origin
            )
            out.write(pair.model_dump_json() + "\n")
            passages[pid] = passage
            forms[form] += 1
            origins[origin] += 1
            ops.update(noise_ops)
    with (args.out / "train_passages.jsonl").open("w", encoding="utf-8") as out:
        for pid, text in passages.items():
            out.write(json.dumps({"pid": pid, "text": text}, ensure_ascii=False) + "\n")

    report = {
        "pairs": len(unique),
        "passages": len(passages),
        "forms": dict(forms),
        "origins": dict(origins),
        "noise_ops": dict(ops.most_common()),
        "dropped": dict(dropped),
    }
    text = json.dumps(report, indent=2)
    (args.out / "train_stats.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
