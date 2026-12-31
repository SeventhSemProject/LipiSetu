"""Bodies the web app uses besides the /search and /ask contracts."""

from typing import Literal

from pydantic import BaseModel, Field

from lipisetu.contracts import DetectedScript, Method


class Health(BaseModel):
    status: Literal["ok"]
    mock: bool
    """True while the results come from the stand-in retriever."""
    methods: list[Method]
    passages: int


class AnalyzeRequest(BaseModel):
    query: str = Field(min_length=1, max_length=512, pattern=r"\S")


class TokenInfo(BaseModel):
    text: str
    tag: Literal["dev", "rom", "eng", "num", "other"]
    candidates: list[str]


class Analysis(BaseModel):
    detected_script: DetectedScript
    tokens: list[TokenInfo]
    transliterator_ok: bool


class ResultTable(BaseModel):
    name: str
    columns: list[str]
    rows: list[list[str]]
