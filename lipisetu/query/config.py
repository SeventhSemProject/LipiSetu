"""Settings from configs/query.yaml."""

from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "configs/query.yaml"


class EnglishPolicy(StrEnum):
    KEEP = "keep"
    TRANSLITERATE = "transliterate"
    BOTH = "both"


class TransliteratorConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    repo: str
    revision: str
    beam_size: int = Field(ge=1)
    threads: int = Field(ge=1)


class QueryConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    top_k: int = Field(ge=1, le=10)
    english_policy: EnglishPolicy
    transliterator: TransliteratorConfig
    word_counts: Path
    word_count_weight: float = Field(ge=0)


def load_query_config(path: Path = DEFAULT_PATH, **overrides: object) -> QueryConfig:
    """Read the config. overrides replace top-level keys, for example top_k=1 in an ablation."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    config = QueryConfig.model_validate(data | overrides)
    # Paths in the config are relative to the repo, whatever folder the program starts in.
    return config.model_copy(update={"word_counts": ROOT / config.word_counts})
