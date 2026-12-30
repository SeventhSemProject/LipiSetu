"""Shared data contracts. Import from here, not from the submodules."""

from lipisetu.contracts.api import (
    AnswerType,
    AskRequest,
    AskResponse,
    DetectedScript,
    Method,
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from lipisetu.contracts.records import (
    Need,
    Passage,
    Query,
    QueryForm,
    QuerySource,
    TrainForm,
    TrainPair,
)
from lipisetu.contracts.trec import Qrel, RunLine, parse_qrel, parse_run_line

CONTRACTS_VERSION = "0.1.0"

__all__ = [
    "CONTRACTS_VERSION",
    "AnswerType",
    "AskRequest",
    "AskResponse",
    "DetectedScript",
    "Method",
    "Need",
    "Passage",
    "Qrel",
    "Query",
    "QueryForm",
    "QuerySource",
    "RunLine",
    "SearchRequest",
    "SearchResponse",
    "SearchResult",
    "TrainForm",
    "TrainPair",
    "parse_qrel",
    "parse_run_line",
]
