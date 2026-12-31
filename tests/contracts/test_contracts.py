import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from lipisetu.contracts import AskResponse, Query, SearchRequest, parse_qrel, parse_run_line
from lipisetu.contracts.files import SCHEMA_DIR, SCHEMAS, check_file, find_files, schema_text

EXAMPLES = SCHEMA_DIR / "examples"
JSON_EXAMPLES = {
    "passage": "passages.jsonl",
    "need": "needs.jsonl",
    "query": "queries.jsonl",
    "train_pair": "train_pairs.jsonl",
    "search_request": "search_request.json",
    "search_response": "search_response.json",
    "ask_request": "ask_request.json",
    "ask_response": "ask_response.json",
}


@pytest.mark.parametrize("name", SCHEMAS)
def test_committed_schema_matches_model(name):
    committed = (SCHEMA_DIR / f"{name}.schema.json").read_text(encoding="utf-8")
    assert committed == schema_text(name), "run `make contracts`"


def test_every_example_is_valid():
    files = list(find_files(EXAMPLES))
    assert len(files) == len(SCHEMAS)
    assert [error for f in files for error in check_file(f)] == []


@pytest.mark.parametrize(("name", "filename"), JSON_EXAMPLES.items())
def test_examples_pass_json_schema(name, filename):
    schema = json.loads(schema_text(name))
    Draft202012Validator.check_schema(schema)
    example = json.loads((EXAMPLES / filename).read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(example)


def _query(**changes):
    base = {
        "qid": "q1",
        "need_id": "n1",
        "form": "rom_human",
        "writer_id": "w1",
        "text": "x",
        "source": "human",
        "created_at": "2026-12-31T00:00:00+05:45",
    }
    return Query.model_validate(base | changes)


def test_human_query_is_accepted():
    assert _query().writer_id == "w1"


@pytest.mark.parametrize(
    "changes",
    [
        {"source": "synthetic"},
        {"form": "rom_itrans"},
        {"form": "rom_itrans", "source": "synthetic"},
        {"writer_id": None},
        {"created_at": "2026-12-31T00:00:00"},
        {"qid": "has space"},
        {"text": "  "},
        {"extra": 1},
    ],
)
def test_bad_queries_are_rejected(changes):
    with pytest.raises(ValidationError):
        _query(**changes)


@pytest.mark.parametrize(
    "body", [{"query": " "}, {"query": "a", "k": 0}, {"query": "a", "method": "D"}]
)
def test_bad_search_requests_are_rejected(body):
    with pytest.raises(ValidationError):
        SearchRequest.model_validate(body)


def test_citation_must_be_a_result():
    body = json.loads((EXAMPLES / "ask_response.json").read_text(encoding="utf-8"))
    with pytest.raises(ValidationError, match="citations not in results"):
        AskResponse.model_validate(body | {"citations": ["other"]})


def test_trec_lines_round_trip():
    run = "q1 Q0 p1 1 2.500000 bm25"
    assert parse_run_line(run).to_line() == run
    assert parse_qrel("n1\t0\tp1\t2").to_line() == "n1 0 p1 2"


@pytest.mark.parametrize("line", ["n1 0 p1", "n1 1 p1 2", "n1 0 p1 3", "n1 0 p1 x"])
def test_bad_qrels_are_rejected(line):
    with pytest.raises(ValueError):
        parse_qrel(line)


def test_check_file_reports_line_and_duplicates(tmp_path: Path):
    line = (EXAMPLES / "passages.jsonl").read_text(encoding="utf-8")
    path = tmp_path / "passages.jsonl"
    path.write_text(line + line + "{}\n", encoding="utf-8")
    errors = check_file(path)
    assert "duplicate pid" in errors[0]
    assert ":3:" in errors[1]
