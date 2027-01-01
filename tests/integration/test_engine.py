"""A query goes through every method, and each response is checked against the contract."""

import pytest

from lipisetu.contracts import AnswerType, AskRequest, AskResponse, Method, Passage, SearchRequest
from lipisetu.pipeline.engine import Engine, build_mock_engine, load_passages
from lipisetu.pipeline.extractive import SNIPPET_CHARS, snippet
from lipisetu.pipeline.stages import STAGES, command
from lipisetu.query import QueryProcessor, load_query_config
from lipisetu.query.config import ROOT

SAMPLE = ROOT / "data/samples/passages.jsonl"
QUERIES = ["सगरमाथा कति अग्लो छ?", "sagarmatha kati aglo cha", "Mount Everest kati height cha?"]


class FakeTransliterator:
    known = {"sagarmatha": "सगरमाथा", "everest": "एभरेस्ट", "kati": "कति", "aglo": "अग्लो", "cha": "छ"}

    def candidates(self, words, k):
        return [(self.known[w.lower()],) if w.lower() in self.known else () for w in words]


def passage(pid, title, text):
    url = f"https://example.org/{pid}"
    return Passage(
        pid=pid, title=title, text=text, url=url, wiki_revid=1, n_words=len(text.split())
    )


@pytest.fixture(scope="module")
def processor():
    return QueryProcessor(load_query_config(), FakeTransliterator())


@pytest.fixture(scope="module")
def engine(processor):
    made_up = [
        passage("p1", "हिमाल", "यो परीक्षणको वाक्य हो। सगरमाथा (एभरेस्ट) अग्लो हिमाल हो।"),
        passage("p2", "नदी", "नदी लामो छ।"),
    ]
    return build_mock_engine({p.pid: p for p in made_up}, processor)


@pytest.mark.parametrize("method", Method)
@pytest.mark.parametrize("text", QUERIES)
def test_every_method_gives_valid_responses(engine, method, text):
    found = engine.search(SearchRequest(query=text, method=method))
    type(found.response).model_validate_json(found.response.model_dump_json())
    assert found.method_used is method
    assert {"normalize", "script_id", "transliterate", "retrieve"} <= set(found.timings_ms)

    asked = engine.ask(AskRequest(query=text, method=method))
    AskResponse.model_validate_json(asked.response.model_dump_json())


@pytest.mark.parametrize("text", QUERIES)
def test_any_script_finds_the_passage_with_method_a(engine, text):
    answer = engine.ask(AskRequest(query=text, method=Method.A)).response
    assert answer.results[0].pid == "p1"
    assert answer.answer == "सगरमाथा (एभरेस्ट) अग्लो हिमाल हो। [1]"
    assert answer.answer_romanized == "sagarmatha (ebhrest) aglo himal ho. [1]"
    assert answer.citations == ["p1"]


def test_plain_bm25_misses_the_romanized_query(engine):
    assert (
        engine.search(SearchRequest(query="sagarmatha", method=Method.BM25)).response.results == []
    )


@pytest.mark.parametrize("text", ["zzzz", "???", "\u200b", "2072"])
def test_no_match_still_gives_an_answer(engine, text):
    assert engine.ask(AskRequest(query=text)).response.citations == []
    engine.search(SearchRequest(query=text))


def test_failures_fall_back(engine, processor):
    class Broken:
        def answer(self, query, passages):
            raise TimeoutError

    only_bm25 = {Method.BM25: engine._retrievers[Method.BM25]}
    small = Engine(processor, only_bm25, engine.passages, Broken())
    outcome = small.ask(AskRequest(query="सगरमाथा", method=Method.C))
    assert outcome.method_used is Method.BM25
    assert outcome.response.answer_type is AnswerType.EXTRACTIVE
    assert outcome.response.citations == ["p1"]


def test_snippet_shows_the_match_and_is_short():
    text = "पहिलो वाक्य यहाँ छ। " * 40 + "सगरमाथा अग्लो छ। " + "अन्तिम वाक्य यहाँ छ। " * 40
    part = snippet(text, {"सगरमाथा"})
    assert part.startswith("… सगरमाथा")
    assert len(part) <= SNIPPET_CHARS + 6


@pytest.mark.skipif(not SAMPLE.exists(), reason="data/samples is not on this branch yet")
def test_sample_passages_work_with_every_method(processor):
    engine = build_mock_engine(load_passages(SAMPLE), processor)
    for method in Method:
        assert engine.search(SearchRequest(query=QUERIES[0], method=method)).response.results


def test_every_stage_script_exists():
    for stage in STAGES.values():
        for step in stage:
            assert (ROOT / step.script).is_file(), step.script


def test_training_pairs_are_checked_for_leaks_last():
    scripts = [step.script for step in STAGES["train-data"]]
    built, dev_set, check = (
        scripts.index(name)
        for name in (
            "scripts/data/build_train_pairs.py",
            "lipisetu/eval/dev_set.py",
            "lipisetu/eval/leakage_check.py",
        )
    )
    assert built < dev_set < check == len(scripts) - 1
    assert "--clean" in STAGES["train-data"][check].args


def test_stage_commands():
    steps = [step for stage in STAGES.values() for step in stage]
    assert command(steps[0])[0] == "bash"
    assert command(STAGES["index"][0])[1:3] == ["-m", "lipisetu.pipeline.build_word_counts"]
