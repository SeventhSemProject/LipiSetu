"""Count the Devanagari words in the passages.

python -m lipisetu.pipeline.build_word_counts PASSAGES OUTPUT
"""

import argparse
from collections import Counter
from collections.abc import Iterable, Iterator
from itertools import islice
from multiprocessing import Pool
from pathlib import Path

from lipisetu.contracts import Passage
from lipisetu.text import fold
from lipisetu.text.tokens import words

MIN_COUNT = 2
WORKERS = 4
CHUNK_LINES = 2000


def count_words(texts: Iterable[str]) -> Counter[str]:
    counts: Counter[str] = Counter()
    for text in texts:
        counts.update(w for w in words(fold(text)) if "\u0900" <= w[0] <= "\u097f")
    return counts


def _count_lines(lines: list[str]) -> Counter[str]:
    return count_words(Passage.model_validate_json(line).text for line in lines)


def _chunks(path: Path) -> Iterator[list[str]]:
    with path.open(encoding="utf-8") as lines:
        while chunk := list(islice(lines, CHUNK_LINES)):
            yield chunk


def build(passages: Path, output: Path) -> int:
    counts: Counter[str] = Counter()
    with Pool(WORKERS) as pool:
        for part in pool.imap_unordered(_count_lines, _chunks(passages)):
            counts.update(part)
    kept = sorted((-n, word) for word, n in counts.items() if n >= MIN_COUNT)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(f"{word}\t{-n}\n" for n, word in kept), encoding="utf-8")
    return len(kept)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("passages", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(f"{build(args.passages, args.output)} words written to {args.output}")
