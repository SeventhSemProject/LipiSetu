"""Stop training if test material is in the training data (rule 3 in CLAUDE.md).

python -m lipisetu.eval.leakage_check                      check; exit code 1 if anything leaks
python -m lipisetu.eval.leakage_check --clean OUT.jsonl    also write the pairs that do not leak

A training pair leaks if
  - its question has character similarity above 0.9 to a test query, or
  - its passage is in the test pool: the source of a need, a judged passage, or in the top 10 of
    any run in results/runs/.
Similarity is 2 * matching characters / total characters (difflib). It is measured twice: on the
text after fold(), and on a rough Roman spelling that is the same for सगरमाथा, sagaramatha and
sagarmatha. The second one finds a test question that is in the training data in another script.
The development set counts as test material, because we choose settings with it.
"""

import argparse
import json
import re
import sys
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np

from lipisetu.contracts import TrainPair, parse_run_line
from lipisetu.query.config import ROOT
from lipisetu.text import fold

LIMIT = 0.9
POOL_DEPTH = 10
TRAIN = ROOT / "data/train"
REPORT = ROOT / "results/components/leakage.json"


@dataclass(frozen=True)
class Leak:
    line: int
    """Line in the training file, starting at 1."""
    reason: str
    found: str
    """The test query or passage it matches."""
    similarity: float | None = None


@dataclass
class TestMaterial:
    __test__ = False  # not a pytest class

    queries: list[str] = field(default_factory=list)
    pids: set[str] = field(default_factory=set)
    texts: set[str] = field(default_factory=set)
    """Folded text of the test passages, to find copies with another pid."""
    sources: dict[str, int] = field(default_factory=dict)
    """How many entries came from each file."""


def _rows(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as lines:
        yield from map(json.loads, lines)


def _table(path: Path) -> Iterator[list[str]]:
    with path.open(encoding="utf-8") as lines:
        yield from (line.split() for line in lines if line.strip())


def load_test_material(root: Path = ROOT) -> TestMaterial:
    """Everything known about the test set so far. Raises FileNotFoundError if there is nothing."""
    bench, found = root / "data/benchmark", TestMaterial()

    def add(path: Path, queries: Iterable[str] = (), pids: Iterable[str] = ()) -> None:
        queries, pids = list(queries), set(pids)
        found.queries += queries
        found.pids |= pids
        found.sources[str(path.relative_to(root))] = len(queries) + len(pids)

    for name in ("needs.jsonl", "needs_draft.jsonl"):
        if (path := bench / name).exists():
            needs = list(_rows(path))
            add(path, (n["description_np"] for n in needs), (n["source_pid"] for n in needs))
    if not found.sources:
        raise FileNotFoundError(f"no needs in {bench}: there is nothing to check against")
    acceptance = root / "tests/acceptance/queries.jsonl"
    dev = root / "data/dev/queries.jsonl"
    for path in (bench / "human_queries.jsonl", bench / "queries.jsonl", acceptance, dev):
        if path.exists():
            add(path, (row["text"] for row in _rows(path)))
    for path in (bench / "qrels.tsv", root / "data/dev/qrels.tsv"):
        if path.exists():
            add(path, pids=(row[2] for row in _table(path)))
    if (path := bench / "judging_tasks.tsv").exists():
        add(path, pids=[row[2] for row in _table(path)][1:])
    for path in sorted((root / "results/runs").glob("*.trec")):
        with path.open(encoding="utf-8") as lines:
            hits = [parse_run_line(line) for line in lines]
        add(path, pids=(hit.pid for hit in hits if hit.rank <= POOL_DEPTH))
    corpus = root / "data/corpus/passages.jsonl"
    if not corpus.exists():
        raise FileNotFoundError(f"{corpus}: needed to find copies of test passages")
    for path in (corpus, root / "data/dev/passages.jsonl"):
        if path.exists():
            found.texts |= {fold(r["text"]) for r in _rows(path) if r["pid"] in found.pids}
    return found


_ROMAN_RULES = (
    (re.compile(r"[^a-z0-9 ]"), ""),
    (re.compile(r"x|ksh"), "ch"),
    (re.compile(r"ph"), "f"),
    (re.compile(r"(?<=[bcdfgjklpst])h+"), ""),
    (re.compile(r"[vw]"), "b"),
    (re.compile(r"ee|ii"), "i"),
    (re.compile(r"oo|uu"), "u"),
    # The inherent vowel is often left out, so a says little.
    (re.compile(r"a"), ""),
    (re.compile(r"(.)\1+"), r"\1"),
)


def roman_key(text: str) -> str:
    """A rough spelling in which the usual ways to type the same Nepali word look alike."""
    from lipisetu.data.romanize import itrans

    text = itrans(fold(text)).lower()
    for pattern, new in _ROMAN_RULES:
        text = pattern.sub(new, text)
    return " ".join(text.split())


def similar_pairs(
    texts: Sequence[str], targets: Sequence[str], limit: float = LIMIT
) -> dict[int, tuple[int, float]]:
    """text index -> (most similar target, similarity), for similarities above the limit.

    difflib is slow, so pairs are first ruled out by an upper bound: the letters two texts share,
    in any order. The bound is never too low, so no pair is missed.
    """
    letters = {c: i for i, c in enumerate(sorted({c for t in targets for c in t}))}
    counts = np.zeros((len(texts), len(letters)), dtype=np.int16)
    for row, text in enumerate(texts):
        for c in text:
            if c in letters:
                counts[row, letters[c]] += 1
    lengths = np.array([len(t) for t in texts])

    best: dict[int, tuple[int, float]] = {}
    for number, target in enumerate(targets):
        if not target:
            continue
        # Only texts of about the same length can be similar enough.
        ratio = limit / (2 - limit)
        near = np.flatnonzero((lengths >= ratio * len(target)) & (lengths * ratio <= len(target)))
        if not len(near):
            continue
        row = np.zeros(len(letters), dtype=np.int16)
        for c in target:
            row[letters[c]] += 1
        used = np.flatnonzero(row)
        shared = np.minimum(counts[np.ix_(near, used)], row[used]).sum(axis=1)
        bound = 2 * shared / (lengths[near] + len(target))
        matcher = SequenceMatcher(None, b=target, autojunk=False)
        for i in near[bound > limit]:
            matcher.set_seq1(texts[i])
            similarity = matcher.ratio()
            if similarity > max(limit, best.get(i, (0, 0.0))[1]):
                best[int(i)] = (number, similarity)
    return best


def find_leaks(
    pairs: Sequence[TrainPair], passages: dict[str, str], test: TestMaterial
) -> list[Leak]:
    leaks = {}
    views: dict[str, Callable[[str], str]] = {"same script": fold, "any script": roman_key}
    targets = list(dict.fromkeys(test.queries))
    for name, view in views.items():
        close = similar_pairs([view(p.query) for p in pairs], [view(q) for q in targets])
        for i, (target, similarity) in close.items():
            reason = f"question similar to a test query ({name})"
            leaks.setdefault(i, Leak(i + 1, reason, targets[target], round(similarity, 3)))
    for i, pair in enumerate(pairs):
        if pair.pos_pid in test.pids:
            leaks.setdefault(i, Leak(i + 1, "passage is in the test pool", pair.pos_pid))
    copies = {pid for pid, text in passages.items() if fold(text) in test.texts}
    for i, pair in enumerate(pairs):
        if pair.pos_pid in copies:
            leaks.setdefault(i, Leak(i + 1, "passage has the text of a test passage", pair.pos_pid))
    return [leaks[i] for i in sorted(leaks)]


def check(pairs_path: Path, passages_path: Path, root: Path = ROOT) -> tuple[list[Leak], dict]:
    """The leaks, and a summary for the report."""
    with pairs_path.open(encoding="utf-8") as lines:
        pairs = [TrainPair.model_validate_json(line) for line in lines]
    passages = {row["pid"]: row["text"] for row in _rows(passages_path)}
    test = load_test_material(root)
    leaks = find_leaks(pairs, passages, test)
    reasons: dict[str, int] = {}
    for leak in leaks:
        reasons[leak.reason] = reasons.get(leak.reason, 0) + 1
    final = (root / "data/benchmark/qrels.tsv").exists()
    return leaks, {
        "passed": not leaks,
        "pairs": len(pairs),
        "leaking_pairs": len(leaks),
        "reasons": reasons,
        "similarity_limit": LIMIT,
        "test_queries": len(set(test.queries)),
        "test_passages": len(test.pids),
        "test_files": test.sources,
        "test_set_is_final": final,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--pairs", type=Path, default=TRAIN / "train_pairs.jsonl")
    parser.add_argument("--passages", type=Path, default=TRAIN / "train_passages.jsonl")
    parser.add_argument("--clean", type=Path, help="write the pairs that do not leak here")
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()

    leaks, summary = check(args.pairs, args.passages)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    for leak in leaks[:10]:
        print(f"  line {leak.line}: {leak.reason}: {leak.found} {leak.similarity or ''}")
    if args.clean:
        bad = {leak.line for leak in leaks}
        with (
            args.pairs.open(encoding="utf-8") as lines,
            args.clean.open("w", encoding="utf-8") as o,
        ):
            o.writelines(line for number, line in enumerate(lines, 1) if number not in bad)
        print(f"{summary['pairs'] - len(bad)} clean pairs written to {args.clean}")
        return 0
    if leaks:
        print("LEAKAGE: do not train on this file. --clean drops these pairs.", file=sys.stderr)
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.exit(main())
