"""Measure IndicXlit on Aksharantar Nepali and choose word_count_weight.

The weight is chosen on nep_valid.json and reported on nep_test.json. No benchmark query is
used. Writes results/components/transliteration.json.

uv run python scripts/text/evaluate_transliteration.py AKSHARANTAR_FOLDER
"""

import argparse
import json
import re
import time
from collections import defaultdict
from pathlib import Path

from lipisetu.query.config import ROOT, load_query_config
from lipisetu.query.transliterate import IndicXlit, Scored, rank
from lipisetu.query.word_counts import WordCounts
from lipisetu.text import fold

REPORT = ROOT / "results/components/transliteration.json"
WEIGHTS = (0.0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5)
Pair = tuple[str, str, str]
A_TO_Z = re.compile(r"^[a-z]+$")


def read_pairs(path: Path) -> list[Pair]:
    """(roman, folded Devanagari, source)"""
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    pairs = [(r["english word"].lower(), fold(r["native word"]), r["source"]) for r in rows]
    return [p for p in pairs if A_TO_Z.match(p[0])]


def recall(
    pairs: list[Pair], decoded: list[list[Scored]], counts: WordCounts, weight: float
) -> dict[str, dict[str, float]]:
    """Accuracy of the model itself, without the fixed list of grammar words."""
    ranked = [rank(scored, counts, weight) for scored in decoded]
    hits: dict[str, list[tuple[bool, bool, bool]]] = defaultdict(list)
    for (_, native, source), candidates in zip(pairs, ranked, strict=True):
        found = [fold(c) == native for c in candidates]
        row = (any(found[:1]), any(found[:3]), any(found[:5]))
        hits["all"].append(row)
        hits[source].append(row)
    return {
        source: {
            "words": len(rows),
            **{
                f"top{k}": round(sum(r[i] for r in rows) / len(rows), 4)
                for i, k in enumerate((1, 3, 5))
            },
        }
        for source, rows in sorted(hits.items())
    }


def query_latency_ms(model: IndicXlit, pairs: list[Pair], n_words: int = 8) -> dict[str, float]:
    words = [roman for roman, _, _ in pairs][: 100 * n_words]
    times = []
    for start in range(0, len(words), n_words):
        began = time.perf_counter()
        model.candidates(words[start : start + n_words], 3)
        times.append((time.perf_counter() - began) * 1000)
    times.sort()
    return {
        "median": round(times[len(times) // 2], 1),
        "p95": round(times[int(len(times) * 0.95)], 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aksharantar", type=Path)
    folder = parser.parse_args().aksharantar
    config = load_query_config()
    if not config.word_counts.exists():
        parser.error(f"{config.word_counts} is missing; run `make index` first")

    valid = read_pairs(folder / "nep_valid.json")
    test = read_pairs(folder / "nep_test.json")
    model = IndicXlit(config)
    counts = WordCounts.load(config.word_counts)
    valid_decoded = model.decode([roman for roman, _, _ in valid])
    test_decoded = model.decode([roman for roman, _, _ in test])
    tuning = {str(w): recall(valid, valid_decoded, counts, w)["all"] for w in WEIGHTS}
    best = max(WEIGHTS, key=lambda w: (tuning[str(w)]["top1"], -w))
    report = {
        "model": f"{config.transliterator.repo}@{config.transliterator.revision}",
        "match": "spellings that are equal after fold()",
        "validation_by_weight": tuning,
        "chosen_weight": best,
        "test_model_order": recall(test, test_decoded, counts, 0.0),
        "test_with_word_counts": recall(test, test_decoded, counts, best),
        "uncached_8_word_query_ms": query_latency_ms(model, test),
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
