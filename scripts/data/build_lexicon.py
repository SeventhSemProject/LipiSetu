"""Build data/lexicon/roman_variants.tsv: Devanagari word -> Roman spellings people used.

Roman words come from public YouTube comments (Nepali-Flow-Roman). Each is matched to a
Devanagari word with IndicXlit, and kept only when the match is confident:
  1. the consonants and the ending agree (lipisetu.data.spelling.same_sounds),
  2. the Devanagari word is common in our Wikipedia passages,
  3. it is clearly more common than any other word that also fits.
Hand-typed pairs from Aksharantar are added as they are. Only counts are written, no comments.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from lipisetu.data.spelling import (
    is_common_english,
    is_romanized_nepali,
    respellings,
    roman_words,
    same_sounds,
)
from lipisetu.query.config import load_query_config
from lipisetu.query.transliterate import IndicXlit
from lipisetu.text.normalize import fold, normalize

COMMENTS = Path("data/raw/nepali_flow_roman/train.parquet")
AKSHARANTAR = Path("data/raw/aksharantar/files")
WORD_COUNTS = Path("models/vocab/word_counts.tsv")
OUT = Path("data/lexicon/roman_variants.tsv")
HUMAN_SOURCES = {"AK-Freq", "AK-Uni"}  # typed by annotators; the rest is mined or names
CANDIDATES = 5
_STARTS_WITH_LETTER = re.compile("[\u0904-\u0939]")


def comment_words(path: Path) -> tuple[Counter[str], dict[str, int]]:
    counts: Counter[str] = Counter()
    kept = 0
    texts = pq.read_table(path, columns=["text"])["text"].to_pylist()
    for text in texts:
        words = roman_words(text)
        if is_romanized_nepali(words):
            kept += 1
            counts.update(words)
    return counts, {"comments": len(texts), "nepali_comments": kept, "words": counts.total()}


class Matcher:
    def __init__(self, min_corpus_count: int, min_ratio: float) -> None:
        lines = WORD_COUNTS.read_text(encoding="utf-8").splitlines()
        self.corpus = {w: int(n) for w, n in (line.split("\t") for line in lines)}
        self.min_corpus_count = min_corpus_count
        self.min_ratio = min_ratio
        self.model = IndicXlit(load_query_config())

    def match(self, words: list[str]) -> dict[str, str]:
        """Roman word -> Devanagari word, for confident matches only."""
        versions = [(word, version) for word in words for version in respellings(word)]
        found = self.model.candidates([v for _, v in versions], CANDIDATES)
        options: dict[str, dict[str, int]] = defaultdict(dict)
        spelling: dict[str, str] = {}
        for (word, _), candidates in zip(versions, found, strict=True):
            for candidate in candidates:
                key = fold(candidate)
                if (
                    key in self.corpus
                    and _STARTS_WITH_LETTER.match(candidate)
                    and same_sounds(word, candidate)
                ):
                    options[word][key] = self.corpus[key]
                    spelling.setdefault(key, candidate)
        matched = {}
        for word, counts in options.items():
            (best, count), *others = sorted(counts.items(), key=lambda x: -x[1])
            rival = others[0][1] if others else 0
            if count >= self.min_corpus_count and count >= self.min_ratio * rival:
                matched[word] = spelling[best]
        return matched


def aksharantar(splits: tuple[str, ...]) -> Counter[tuple[str, str]]:
    pairs: Counter[tuple[str, str]] = Counter()
    for split in splits:
        with (AKSHARANTAR / f"nep_{split}.json").open(encoding="utf-8") as lines:
            for line in lines:
                row = json.loads(line)
                if row["source"] in HUMAN_SOURCES:
                    pairs[normalize(row["native word"]), row["english word"].lower()] += 1
    return pairs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-count", type=int, default=5, help="times a spelling must be seen")
    parser.add_argument("--min-corpus-count", type=int, default=20)
    parser.add_argument("--min-ratio", type=float, default=3.0)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    counts, stats = comment_words(COMMENTS)
    words = sorted(
        w
        for w, n in counts.items()
        if n >= args.min_count and len(w) > 1 and not is_common_english(w)
    )
    matcher = Matcher(args.min_corpus_count, args.min_ratio)
    matched = matcher.match(words)

    # How often the method is right, on hand-typed pairs that were not used to build it.
    gold: dict[str, set[str]] = defaultdict(set)
    for native, roman in aksharantar(("train", "valid", "test")):
        gold[roman].add(fold(native))
    check = matcher.match(sorted(gold))
    correct = sum(fold(native) in gold[roman] for roman, native in check.items())

    rows: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    for roman, native in matched.items():
        rows[native, roman][0] += counts[roman]
    for (native, roman), n in aksharantar(("train", "valid")).items():
        rows[native, roman][1] += n
    args.out.parent.mkdir(parents=True, exist_ok=True)
    totals: Counter[str] = Counter()
    for (native, _), (a, b) in rows.items():
        totals[native] += a + b
    with args.out.open("w", encoding="utf-8") as out:
        out.write("devanagari\troman\tcount\tcomments\taksharantar\n")
        for (native, roman), (a, b) in sorted(
            rows.items(), key=lambda r: (-totals[r[0][0]], r[0][0], -sum(r[1]), r[0][1])
        ):
            out.write(f"{native}\t{roman}\t{a + b}\t{a}\t{b}\n")

    stats |= {
        "spellings_looked_up": len(words),
        "spellings_matched": len(matched),
        "share_of_words_matched": round(sum(counts[w] for w in matched) / counts.total(), 3),
        "lexicon_rows": len(rows),
        "lexicon_words": len(totals),
        "check_on_aksharantar": {
            "pairs": len(gold),
            "matched": len(check),
            "correct": correct,
            "precision": round(correct / len(check), 3),
        },
    }
    text = json.dumps(stats, indent=2)
    Path("data/interim/lexicon_stats.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
