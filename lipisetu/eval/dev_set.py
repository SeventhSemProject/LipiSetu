"""Build the development set, used for every choice we make before the benchmark is scored.

The benchmark needs must stay unseen, so this set comes from somewhere else: questions of
nepali_SQuAD (machine-translated) and the passage each one was asked about. The training script
leaves these passages out.

python -m lipisetu.eval.dev_set      reads data/train/, writes data/dev/

Forms: dev is the original question. rom_itrans and rom_uroman are clean machine romanization, as
in the benchmark. rom_noisy adds the spelling noise. All Romanized queries here are synthetic.
"""

import argparse
import json
import random
from pathlib import Path

from lipisetu.contracts import TrainPair
from lipisetu.data.noise import NoiseGenerator
from lipisetu.data.romanize import ROMANIZERS
from lipisetu.query.config import ROOT

TRAIN = ROOT / "data/train"
OUT = ROOT / "data/dev"
NEEDS = 200
PASSAGES = 10_000
SEED = 20270103


def choose(pairs: list[TrainPair], n: int, rng: random.Random) -> list[TrainPair]:
    """n questions about n different passages, in their original Devanagari."""
    first = {}
    for pair in pairs:
        if pair.origin == "nepali_squad" and pair.form == "dev":
            first.setdefault(pair.pos_pid, pair)
    return rng.sample(sorted(first.values(), key=lambda p: p.pos_pid), n)


def dev_pids(folder: Path = OUT) -> set[str]:
    """Passages that must not be trained on."""
    return {line.split()[2] for line in (folder / "qrels.tsv").read_text("utf-8").splitlines()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=TRAIN)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    rng = random.Random(SEED)
    with (args.train / "train_pairs.jsonl").open(encoding="utf-8") as lines:
        chosen = choose([TrainPair.model_validate_json(line) for line in lines], NEEDS, rng)
    with (args.train / "train_passages.jsonl").open(encoding="utf-8") as lines:
        passages = {row["pid"]: row for row in map(json.loads, lines)}

    settings = NoiseGenerator.from_config()
    # Another seed, so these are not the same draws as in the training pairs.
    noise = NoiseGenerator(
        settings.probabilities, settings.real_variant, settings.variants, seed=SEED
    )
    queries, qrels = [], []
    for i, pair in enumerate(chosen, start=1):
        need_id = f"dev{i:03d}"
        base = ("rom_itrans", "rom_uroman")[i % 2]
        forms = {"dev": pair.query}
        forms |= {form: romanize(pair.query) for form, romanize in ROMANIZERS.items()}
        forms["rom_noisy"] = noise.romanize(pair.query, base).text
        for form, text in forms.items():
            queries.append(
                {"qid": f"{need_id}-{form}", "need_id": need_id, "form": form, "text": text}
                | {"writer_id": None, "source": "synthetic"}
            )
        qrels.append(f"{need_id} 0 {pair.pos_pid} 1")

    needed = {pair.pos_pid for pair in chosen}
    others = rng.sample(sorted(set(passages) - needed), PASSAGES - len(needed))
    kept = needed | set(others)
    args.out.mkdir(parents=True, exist_ok=True)

    def write(name: str, lines: list[str]) -> None:
        (args.out / name).write_text("\n".join(lines) + "\n", encoding="utf-8")

    write("queries.jsonl", [json.dumps(q, ensure_ascii=False) for q in queries])
    write("qrels.tsv", qrels)
    rows = [json.dumps(r, ensure_ascii=False) for pid, r in passages.items() if pid in kept]
    write("passages.jsonl", rows)
    print(f"{len(chosen)} needs, {len(queries)} queries, {len(rows)} passages in {args.out}")


if __name__ == "__main__":
    main()
