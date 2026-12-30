"""Common grammar words with fixed readings, such as cha/chha/xa -> छ."""

from functools import cache
from pathlib import Path

_PATH = Path(__file__).with_name("function_words.tsv")


@cache
def function_words() -> dict[str, tuple[str, ...]]:
    """Roman spelling -> Devanagari forms, most likely first."""
    found: dict[str, list[str]] = {}
    for line in _PATH.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            native, spellings = line.split("\t")
            for spelling in spellings.split():
                found.setdefault(spelling, []).append(native)
    return {spelling: tuple(forms) for spelling, forms in found.items()}
