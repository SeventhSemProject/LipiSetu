import json

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from lipisetu.contracts import AskResponse, Method, Passage, SearchResponse
from lipisetu.pipeline.engine import build_engine

QUERIES = ["सगरमाथा कति अग्लो छ?", "sagarmatha kati aglo cha", "Mount Everest kati height cha?"]


@pytest.fixture(scope="module")
def client():
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("MOCK", "1")
        with TestClient(create_app()) as client:
            yield client


def test_health_says_the_results_are_mock(client):
    body = client.get("/health").json()
    assert body["mock"] is True
    assert body["passages"] == 500
    assert set(body["methods"]) == {m.value for m in Method}


@pytest.mark.parametrize("query", QUERIES)
def test_search_and_ask_follow_the_contract(client, query):
    found = client.post("/search", json={"query": query, "k": 3, "method": "A"})
    assert found.status_code == 200
    assert len(SearchResponse.model_validate_json(found.text).results) <= 3
    answer = client.post("/ask", json={"query": query})
    assert answer.status_code == 200
    assert AskResponse.model_validate_json(answer.text).answer_romanized


def test_nothing_found_is_still_a_valid_answer(client):
    answer = AskResponse.model_validate_json(client.post("/ask", json={"query": "🙂"}).text)
    assert answer.citations == [] and answer.results == []


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"query": ""},
        {"query": "   "},
        {"query": "x" * 513},
        {"query": "नेपाल", "k": 0},
        {"query": "नेपाल", "method": "best"},
        {"query": "नेपाल", "extra": 1},
    ],
)
@pytest.mark.parametrize("path", ["/search", "/ask"])
def test_bad_requests_are_rejected(client, path, body):
    assert client.post(path, json=body).status_code == 422


def test_headers_carry_the_method_and_the_time_per_stage(client):
    headers = client.post("/ask", json={"query": QUERIES[1], "method": "C"}).headers
    assert headers["X-Method-Used"] == "C"
    for stage in ("normalize", "script_id", "transliterate", "retrieve", "generate", "total"):
        assert f"{stage};dur=" in headers["Server-Timing"]


def test_the_log_has_timings_but_not_the_query(client, caplog):
    with caplog.at_level("INFO", logger="uvicorn.error"):
        client.post("/search", json={"query": "sagarmatha"})
    message = next(r.getMessage() for r in caplog.records if r.getMessage().startswith("timing"))
    assert json.loads(message.removeprefix("timing "))["ms"]["total"] > 0
    assert "sagarmatha" not in message


def test_analyze_tags_every_word(client):
    body = client.post("/analyze", json={"query": "Mount Everest kati अग्लो"}).json()
    assert [t["text"] for t in body["tokens"]] == ["Mount", "Everest", "kati", "अग्लो"]
    assert body["tokens"][2]["tag"] == "rom"
    assert body["tokens"][3] == {"text": "अग्लो", "tag": "dev", "candidates": []}


def test_passage(client):
    assert Passage.model_validate_json(client.get("/passage/ne804-0").text).title == "नेपाल"
    assert client.get("/passage/none").status_code == 404


def test_missing_data_stops_with_a_plain_message(monkeypatch):
    def no_corpus(_mock):
        raise FileNotFoundError("data/corpus/passages.jsonl")

    monkeypatch.setenv("MOCK", "0")
    with pytest.raises(SystemExit, match="make data index"):
        create_app(no_corpus)


def test_mock_is_only_used_when_asked_for(monkeypatch):
    asked = []

    def load(mock):
        asked.append(mock)
        return build_engine(mock=True)

    monkeypatch.delenv("MOCK", raising=False)
    create_app(load)
    monkeypatch.setenv("MOCK", "1")
    create_app(load)
    assert asked == [False, True]


def test_results_come_from_the_csv_files(tmp_path):
    def app():
        return TestClient(create_app(lambda _: build_engine(mock=True), tables=tmp_path))

    with app() as client:
        assert client.get("/results").json() == []
        (tmp_path / "demo.csv").write_text("run,score\nx,example\n", encoding="utf-8")
        assert client.get("/results").json() == [
            {"name": "demo", "columns": ["run", "score"], "rows": [["x", "example"]]}
        ]
