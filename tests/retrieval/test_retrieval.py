import json

import numpy as np
import pytest

from lipisetu.contracts import Method
from lipisetu.pipeline.interfaces import Hit
from lipisetu.query import QueryProcessor, load_query_config
from lipisetu.retrieval import NotBuilt, load_retrievers
from lipisetu.retrieval.analyzers import ANALYZERS, char_ngrams, fold_words, stem
from lipisetu.retrieval.config import load_retrieval_config
from lipisetu.retrieval.dense import DenseIndex, DenseRetriever, embed_corpus
from lipisetu.retrieval.loading import Library
from lipisetu.retrieval.ranking import reciprocal_rank_fusion, top_hits

PASSAGES = [
    ("p1", "सगरमाथा", "सगरमाथा संसारको सबैभन्दा अग्लो हिमाल हो।"),
    ("p2", "कोशी", "कोशी नेपालको ठूलो नदी हो।"),
    ("p3", "पोखरा", "पोखरामा फेवा ताल छ।"),
]


class FakeTransliterator:
    known = {"sagarmatha": ("सागरमाथा", "सगरमाथा"), "aglo": ("अग्लो",)}

    def candidates(self, words, k):
        return [self.known.get(w.lower(), ())[:k] for w in words]


@pytest.fixture
def process():
    return QueryProcessor(load_query_config(), FakeTransliterator()).process


@pytest.fixture
def config(tmp_path):
    folders = {"index_dir": tmp_path / "index", "cache_dir": tmp_path / "cache"}
    return load_retrieval_config().model_copy(update=folders)


@pytest.fixture
def passages(tmp_path):
    path = tmp_path / "passages.jsonl"
    rows = [json.dumps({"pid": p, "title": t, "text": x}) for p, t, x in PASSAGES]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("नेपालको", "नेपाल"),
        ("घरहरूमा", "घर"),
        ("आमा", "आमा"),  # mother, not आ + मा
        ("सीमा", "सीमा"),
        ("को", "को"),
        ("nepal", "nepal"),
    ],
)
def test_stem(word, expected):
    assert stem(word) == expected


def test_char_ngrams_mark_word_edges():
    assert char_ngrams("nepal") == ("_nep", "nepa", "epal", "pal_")
    assert char_ngrams("छ") == ("_छ_",)


@pytest.mark.parametrize("analyzer", ANALYZERS)
def test_spelling_variants_give_the_same_terms(analyzer):
    analyze = ANALYZERS[analyzer]
    assert analyze(fold_words("सङ्घ २०७२")) == analyze(fold_words("संघ 2072"))


@pytest.mark.parametrize("analyzer", ANALYZERS)
def test_bm25_finds_only_the_script_it_is_given(passages, config, process, analyzer):
    library = Library(passages, config)
    assert library.build_bm25(analyzer)
    assert not library.build_bm25(analyzer)  # kept, not built twice

    plain = Library(passages, config).bm25(analyzer, transliterated=False)
    method_a = Library(passages, config).bm25(analyzer, transliterated=True)
    assert plain.search(process("सगरमाथा कति अग्लो छ?"), 10)[0].pid == "p1"
    assert plain.search(process("sagarmatha aglo"), 10) == []
    assert method_a.search(process("sagarmatha aglo"), 10)[0].pid == "p1"


def test_index_is_not_used_for_other_passages(passages, config):
    Library(passages, config).build_bm25("raw")
    passages.write_text(passages.read_text("utf-8").splitlines()[0] + "\n", encoding="utf-8")
    with pytest.raises(NotBuilt):
        Library(passages, config).bm25("raw", transliterated=False)


def test_load_retrievers_skips_what_is_not_ready(passages, config, process):
    with pytest.raises(NotBuilt):
        load_retrievers(passages, config)
    Library(passages, config).build_bm25(config.bm25.default)
    ready = load_retrievers(passages, config)
    assert set(ready) == {Method.BM25, Method.A}
    assert ready[Method.A].search(process("sagarmatha"), 1)[0].pid == "p1"


def test_top_hits_breaks_ties_by_corpus_order():
    scores = np.array([1.0, 3.0, 1.0, 3.0, 0.0])
    pids = list("abcde")
    assert [h.pid for h in top_hits(scores, pids, 3)] == ["b", "d", "a"]
    assert [h.pid for h in top_hits(scores, pids, 10, above=0.0)] == ["b", "d", "a", "c"]
    assert top_hits(np.array([]), [], 5) == []


def test_fusion_adds_reciprocal_ranks():
    first = [Hit("a", 9.0), Hit("b", 8.0)]
    second = [Hit("b", 0.9), Hit("c", 0.8)]
    fused = reciprocal_rank_fusion([first, second], k=10, rrf_k=60)
    assert [h.pid for h in fused] == ["b", "a", "c"]
    assert fused[0].score == pytest.approx(1 / 62 + 1 / 61)


class FakeEncoder:
    """One dimension per passage; counts how much it was asked to encode."""

    def __init__(self):
        self.encoded = 0

    def passages(self, texts):
        self.encoded += len(texts)
        return np.eye(len(PASSAGES), dtype=np.float32)[: len(texts)]

    def queries(self, texts):
        devanagari = "सागरमाथा" in texts[0]
        vector = [0.9, 0.1, 0.2] if devanagari else [0.1, 0.9, 0.2]
        return np.array([vector], dtype=np.float32)


def test_dense_search_uses_cached_vectors(passages, config, process, tmp_path):
    pytest.importorskip("faiss")
    corpus = Library(passages, config).corpus
    encoder = FakeEncoder()
    embed_corpus(encoder, corpus, tmp_path / "vectors")
    embed_corpus(encoder, corpus, tmp_path / "vectors")
    assert encoder.encoded == len(PASSAGES)

    index = DenseIndex.load(encoder, tmp_path / "vectors")
    query = process("sagarmatha")
    typed = DenseRetriever(index, transliterated=False).search(query, 10)
    transliterated = DenseRetriever(index, transliterated=True).search(query, 10)
    assert [h.pid for h in typed] == ["p2", "p3", "p1"]
    assert [h.pid for h in transliterated] == ["p1", "p3", "p2"]
