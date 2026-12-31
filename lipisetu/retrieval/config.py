"""Settings from configs/retrieval.yaml."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from lipisetu.contracts import Method
from lipisetu.query.config import ROOT
from lipisetu.retrieval.analyzers import ANALYZERS

DEFAULT_PATH = ROOT / "configs/retrieval.yaml"


class _Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class BM25Config(_Settings):
    analyzers: list[str]
    default: str
    k1: float = Field(gt=0)
    b: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def _known(self) -> "BM25Config":
        unknown = set(self.analyzers) - set(ANALYZERS)
        if unknown:
            raise ValueError(f"unknown analyzers: {sorted(unknown)}")
        if self.default not in self.analyzers:
            raise ValueError(f"default analyzer {self.default} is not in the list")
        return self


class DenseModel(_Settings):
    repo: str
    """A Hugging Face repo, or a folder relative to the repo root."""
    revision: str | None
    query_prefix: str
    passage_prefix: str
    max_tokens: int = Field(ge=16)


class DenseConfig(_Settings):
    default: str
    method_b: str | None
    threads: int = Field(ge=1)
    models: dict[str, DenseModel]

    @model_validator(mode="after")
    def _known(self) -> "DenseConfig":
        for name in (self.default, self.method_b):
            if name is not None and name not in self.models:
                raise ValueError(f"no settings for dense model {name}")
        return self


class FusionConfig(_Settings):
    rrf_k: int = Field(ge=1)
    depth: int = Field(ge=1)


class RetrievalConfig(_Settings):
    index_dir: Path
    cache_dir: Path
    methods: list[Method]
    bm25: BM25Config
    dense: DenseConfig
    fusion: FusionConfig


def load_retrieval_config(path: Path = DEFAULT_PATH) -> RetrievalConfig:
    config = RetrievalConfig.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    folders = {"index_dir": ROOT / config.index_dir, "cache_dir": ROOT / config.cache_dir}
    return config.model_copy(update=folders)
