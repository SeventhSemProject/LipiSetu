"""Fine-tune multilingual-e5-small on Devanagari and romanized questions (Method B).

A person runs this on a GPU, usually through notebooks/train_method_b_kaggle.ipynb.

  python scripts/train_method_b.py --seed 1 --out models/method-b/seed1
  python scripts/train_method_b.py --limit 64 --epochs 1 --batch 8 --dev-passages 300 --out ...
                                                      a quick test on a CPU

It stops if the leakage check fails. Clean the pairs first:
  python -m lipisetu.eval.leakage_check --clean data/train/train_pairs_clean.jsonl

Choose the learning rate and epochs with the development scores of one seed, then train three
seeds with the same values. Each run writes the model and training.json (settings, leakage
summary, development scores before and after).
"""

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np

from lipisetu.contracts import TrainPair
from lipisetu.eval.leakage_check import check
from lipisetu.eval.metrics import read_qrels, read_queries
from lipisetu.query.config import ROOT
from lipisetu.retrieval.config import load_retrieval_config

TRAIN = ROOT / "data/train"
DEV = ROOT / "data/dev"


def dev_scores(model, settings, limit: int | None) -> dict[str, float]:
    """nDCG@10 per form. Each question has one relevant passage, so nDCG is 1 / log2(1 + rank)."""
    qrels = {need: next(iter(pids)) for need, pids in read_qrels(DEV / "qrels.tsv").items()}
    with (DEV / "passages.jsonl").open(encoding="utf-8") as lines:
        passages = {row["pid"]: row["text"] for row in map(json.loads, lines)}
    if limit:
        others = [pid for pid in passages if pid not in set(qrels.values())]
        kept = {*qrels.values(), *others[:limit]}
        passages = {pid: text for pid, text in passages.items() if pid in kept}
    queries = read_queries(DEV / "queries.jsonl")

    def encode(texts: list[str]) -> np.ndarray:
        return model.encode(texts, batch_size=64, normalize_embeddings=True)

    pids = list(passages)
    position = {pid: i for i, pid in enumerate(pids)}
    scores = encode([settings.query_prefix + q.text for q in queries]) @ (
        encode([settings.passage_prefix + passages[pid] for pid in pids]).T
    )
    found: dict[str, list[float]] = {}
    for query, row in zip(queries, scores, strict=True):
        rank = 1 + int((row > row[position[qrels[query.need_id]]]).sum())
        found.setdefault(query.form, []).append(1 / np.log2(1 + rank) if rank <= 10 else 0.0)
    return {form: round(float(np.mean(values)), 4) for form, values in found.items()}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--pairs", type=Path, default=TRAIN / "train_pairs_clean.jsonl")
    parser.add_argument("--passages", type=Path, default=TRAIN / "train_passages.jsonl")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch", type=int, default=64)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--limit", type=int, help="use only this many pairs (for a quick test)")
    parser.add_argument("--dev-passages", type=int, help="shrink the dev corpus (quick test)")
    args = parser.parse_args()

    if not args.pairs.exists():
        parser.error(f"{args.pairs} does not exist; see the start of this file")
    leaks, leakage = check(args.pairs, args.passages)
    if leaks:
        print(f"{len(leaks)} training pairs leak test material. Not training.", file=sys.stderr)
        return 1
    print(f"leakage check passed against {leakage['test_queries']} test queries")

    import torch
    from datasets import Dataset
    from sentence_transformers import (
        SentenceTransformer,
        SentenceTransformerTrainer,
        SentenceTransformerTrainingArguments,
    )
    from sentence_transformers.sentence_transformer.losses import MultipleNegativesRankingLoss
    from sentence_transformers.sentence_transformer.training_args import BatchSamplers

    settings = load_retrieval_config().dense.models["e5-small"]
    model = SentenceTransformer(settings.repo, revision=settings.revision)
    # Longer passages are cut in training only. The index uses the full length.
    model.max_seq_length = args.max_tokens

    with args.passages.open(encoding="utf-8") as lines:
        texts = {row["pid"]: row["text"] for row in map(json.loads, lines)}
    with args.pairs.open(encoding="utf-8") as lines:
        pairs = [TrainPair.model_validate_json(line) for line in lines][: args.limit]
    data = Dataset.from_dict(
        {
            "anchor": [settings.query_prefix + p.query for p in pairs],
            "positive": [settings.passage_prefix + texts[p.pos_pid] for p in pairs],
        }
    )
    before = dev_scores(model, settings, args.dev_passages)
    print("development nDCG@10 before:", before, flush=True)

    gpu = torch.cuda.is_available()
    start = time.time()
    trainer = SentenceTransformerTrainer(
        model=model,
        args=SentenceTransformerTrainingArguments(
            output_dir=str(args.out / "checkpoints"),
            num_train_epochs=args.epochs,
            per_device_train_batch_size=args.batch,
            learning_rate=args.lr,
            warmup_steps=max(1, len(pairs) // args.batch * args.epochs // 10),
            fp16=gpu,
            seed=args.seed,
            # The other passages in a batch are the wrong answers, so none may appear twice.
            batch_sampler=BatchSamplers.NO_DUPLICATES,
            save_strategy="no",
            logging_steps=50,
            report_to="none",
        ),
        train_dataset=data,
        loss=MultipleNegativesRankingLoss(model),
    )
    trainer.train()
    minutes = (time.time() - start) / 60
    after = dev_scores(model, settings, args.dev_passages)
    print("development nDCG@10 after:", after)

    model.max_seq_length = settings.max_tokens
    model.save_pretrained(str(args.out / "model"))
    about = {
        "base": {"repo": settings.repo, "revision": settings.revision},
        "arguments": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
        "pairs": len(pairs),
        "minutes": round(minutes, 1),
        "device": torch.cuda.get_device_name() if gpu else f"cpu ({platform.processor()})",
        "leakage": leakage,
        "dev_ndcg@10_before": before,
        "dev_ndcg@10_after": after,
    }
    (args.out / "training.json").write_text(json.dumps(about, indent=2) + "\n", encoding="utf-8")
    print(f"model and training.json written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
