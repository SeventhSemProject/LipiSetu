"""Read the passages once, and tell whether an index still belongs to them."""

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Corpus:
    pids: list[str]
    texts: list[str]
    """Title and text of each passage. Every retriever searches both."""
    fingerprint: str


def file_fingerprint(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()[:16]


def load_corpus(path: Path) -> Corpus:
    """Read a passages file. title is optional, because the training passages have none."""
    pids, texts = [], []
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            pids.append(row["pid"])
            texts.append(f"{row['title']}\n{row['text']}" if row.get("title") else row["text"])
    return Corpus(pids, texts, file_fingerprint(path))


def write_pids(folder: Path, pids: Sequence[str]) -> None:
    (folder / "pids.txt").write_text("\n".join(pids) + "\n", encoding="utf-8")


def read_pids(folder: Path) -> list[str]:
    return (folder / "pids.txt").read_text(encoding="utf-8").splitlines()
