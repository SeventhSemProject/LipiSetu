import pytest

from lipisetu.contracts import DetectedScript
from lipisetu.query import EnglishPolicy, QueryProcessor, load_query_config
from lipisetu.query import processor as processor_module
from lipisetu.query.transliterate import (
    IndicXlit,
    TransliteratorUnavailable,
    rank,
)
from lipisetu.query.word_counts import WordCounts

FAKE = {
    "sagarmatha": ("सगरमाथा", "सागरमाथा"),
    "kati": ("कति",),
    "height": ("हाइट", "हेट"),
}


class FakeTransliterator:
    def candidates(self, words, k):
        return [FAKE.get(w.lower(), ())[:k] for w in words]


def make(**overrides):
    return QueryProcessor(load_query_config(**overrides), FakeTransliterator())


def test_romanized_query():
    result = make(top_k=2).process("sagarmatha kati?")
    assert result.detected_script is DetectedScript.ROMANIZED
    assert result.transliterations == ("सगरमाथा कति?", "सागरमाथा कति?")
    assert result.search_text == "सगरमाथा सागरमाथा कति"
    assert set(result.timings_ms) == {"normalize", "script_id", "transliterate"}


def test_top_1():
    result = make(top_k=1).process("sagarmatha kati")
    assert result.transliterations == ("सगरमाथा कति",)
    assert result.search_text == "सगरमाथा कति"


def test_devanagari_query_is_only_cleaned():
    result = make().process("  सगरमाथा  कति अग्लो छ? ")
    assert result.normalized == "सगरमाथा कति अग्लो छ?"
    assert result.transliterations == ()
    assert result.search_text == "सगरमाथा कति अग्लो छ"


@pytest.mark.parametrize(
    ("policy", "search_text"),
    [
        (EnglishPolicy.KEEP, "कति height"),
        (EnglishPolicy.TRANSLITERATE, "कति हाइट"),
        (EnglishPolicy.BOTH, "कति height हाइट"),
    ],
)
def test_english_policies(policy, search_text):
    assert make(top_k=1, english_policy=policy).process("kati height").search_text == search_text


def test_word_without_candidates_is_kept():
    assert make(top_k=1).process("kati nagarkot").search_text == "कति nagarkot"


@pytest.mark.parametrize("query", ["", "???", "2072", "😀", "सगरमाथा height"])
def test_odd_queries_do_not_fail(query):
    make().process(query)


def test_query_still_works_without_the_model(monkeypatch):
    def fail(config):
        raise TransliteratorUnavailable("offline")

    monkeypatch.setattr(processor_module, "IndicXlit", fail)
    broken = QueryProcessor(load_query_config())
    result = broken.process("sagarmatha kati")
    assert result.transliterator_ok is False
    assert result.search_text == "sagarmatha kati"
    assert result.transliterations == ()
    assert broken.process("सगरमाथा").transliterator_ok is True


def test_word_counts_move_a_common_word_up():
    scored = [("सागरमाथा", -0.30), ("सगरमाथा", -0.35)]
    counts = WordCounts({"सगरमाथा": 500, "नेपाल": 5000})
    assert rank(scored, None, 0.1)[0] == "सागरमाथा"
    assert rank(scored, counts, 0.1)[0] == "सगरमाथा"


def test_real_model():
    try:
        model = IndicXlit(load_query_config())
    except TransliteratorUnavailable as exc:
        pytest.skip(str(exc))
    nepal, cha, empty = model.candidates(["Nepal", "cha", "42"], 3)
    assert nepal[0] == "नेपाल"
    assert cha == ("छ",)
    assert empty == ()
    assert "सगरमाथा" in model.candidates(["sagarmatha"], 3)[0]
