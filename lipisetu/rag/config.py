"""Settings from configs/rag.yaml."""

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from lipisetu.query.config import ROOT

DEFAULT_PATH = ROOT / "configs/rag.yaml"


class GeneratorConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    url: str = Field(pattern=r"^https?://")
    model: str
    api_key_env: str | None = None
    extra_body: dict[str, Any] = {}  # more fields for the request, for one server or model


class RagConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    generator: str | None
    top_k: int = Field(ge=1, le=20)
    max_passage_chars: int = Field(ge=200)
    timeout_seconds: float = Field(gt=0)
    max_answer_tokens: int = Field(ge=16)
    generators: dict[str, GeneratorConfig]

    @model_validator(mode="after")
    def _known(self) -> "RagConfig":
        if self.generator is not None and self.generator not in self.generators:
            raise ValueError(f"no settings for generator {self.generator}")
        return self


def load_rag_config(path: Path = DEFAULT_PATH) -> RagConfig:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if name := os.environ.get("RAG_GENERATOR"):
        data["generator"] = None if name == "none" else name
    if (url := os.environ.get("GENERATOR_URL")) and data["generator"] in data["generators"]:
        data["generators"][data["generator"]]["url"] = url
    return RagConfig.model_validate(data)
