import pytest

from lipisetu.eval.failures import failed_queries, loss_per_label
from lipisetu.eval.metrics import QueryInfo


def test_only_queries_that_devanagari_solves_count_as_failed():
    queries = [
        QueryInfo("n1-d", "n1", "dev", "w1", ""),
        QueryInfo("n1-r", "n1", "rom_human", "w2", ""),
        QueryInfo("n1-s", "n1", "rom_human", "w3", ""),
        QueryInfo("n2-d", "n2", "dev", "w1", ""),
        QueryInfo("n2-r", "n2", "rom_human", "w2", ""),
    ]
    ndcg = {"n1-d": 0.8, "n1-r": 0.0, "n1-s": 0.5, "n2-d": 0.0, "n2-r": 0.0}
    hits = {"n1-d": 1.0, "n1-r": 0.0, "n1-s": 0.5, "n2-d": 0.0, "n2-r": 0.0}
    found = failed_queries(ndcg, hits, queries, ("rom_human",))
    assert [(q.qid, loss) for q, loss in found] == [("n1-r", 0.8)]


def row(main, extra="", lost="0.5"):
    return {"qid": "q", "method": "A", "main_label": main, "extra_labels": extra, "lost_ndcg": lost}


def test_loss_per_label():
    rows = loss_per_label([row("NAME", "VOWEL"), row("NAME", lost="0.7"), row("SCHWA", "NAME")])
    assert [(r["label"], r["failed_queries"], r["extra"]) for r in rows] == [
        ("NAME", 2, 1),
        ("SCHWA", 1, 0),
        ("VOWEL", 0, 1),
    ]
    assert rows[0]["mean_lost_ndcg"] == 0.6


@pytest.mark.parametrize("label", ["", "TYPO"])
def test_missing_or_unknown_labels_are_an_error(label):
    with pytest.raises(ValueError, match="label"):
        loss_per_label([row(label)])
