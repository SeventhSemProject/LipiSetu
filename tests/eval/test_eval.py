import math

import numpy as np
import pytest

from lipisetu.contracts import TrainPair
from lipisetu.eval.leakage_check import TestMaterial, find_leaks, load_test_material, roman_key
from lipisetu.eval.metrics import CONDENSED, PRIMARY, QueryInfo, by_need, paired, score_queries
from lipisetu.eval.report import gap_table, proxy_table, recovery_table
from lipisetu.eval.stats import bootstrap_ci, holm, kendall_tau, paired_randomization


def pair(query, pid="t1"):
    return TrainPair(query=query, pos_pid=pid, form="dev", noise_ops=[], origin="test")


TEST = TestMaterial(queries=["सगरमाथाको उचाइ कति मिटर छ?"], pids={"ne1-0"}, texts={"उही पाठ"})


@pytest.mark.parametrize(
    ("query", "pid", "reason"),
    [
        ("सगरमाथाको उचाइ कति मिटर छ?", "t1", "same script"),
        ("सगरमाथाको उचाई कति मीटर छ", "t1", "same script"),
        ("sagarmathako uchai kati mitar chha?", "t1", "any script"),
        ("नेपालको राजधानी कुन हो?", "ne1-0", "test pool"),
        ("नेपालको राजधानी कुन हो?", "copy", "text of a test passage"),
    ],
)
def test_leaks_are_found(query, pid, reason):
    (leak,) = find_leaks([pair(query, pid)], {"copy": "उही पाठ", "t1": "अर्को पाठ"}, TEST)
    assert reason in leak.reason
    assert leak.line == 1


def test_other_questions_do_not_leak():
    pairs = [pair("नेपालको राजधानी कुन हो?"), pair("kosi nadi kaha cha?")]
    assert find_leaks(pairs, {"t1": "अर्को पाठ"}, TEST) == []


def test_roman_key_joins_the_usual_spellings():
    keys = {
        roman_key(w) for w in ("सगरमाथा छ", "sagaramatha chha", "sagarmaathaa cha", "sagarmatha xa")
    }
    assert len(keys) == 1


def test_missing_test_set_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_test_material(tmp_path)


def info(qid, need, form="dev", writer=None):
    return QueryInfo(qid, need, form, writer, "")


def test_metrics_match_hand_computed_values():
    pytest.importorskip("ranx")
    queries = [info("q1", "n1"), info("q2", "n2"), info("q3", "n3")]
    qrels = {"n1": {"a": 2, "b": 1, "x": 0}, "n2": {"c": 1}, "n3": {"d": 0}}
    values = score_queries({"q1": ["u", "b", "x", "a"]}, queries, qrels)

    ideal = 2 + 1 / math.log2(3)
    assert values[PRIMARY]["q1"] == pytest.approx((1 / math.log2(3) + 2 / math.log2(5)) / ideal)
    assert values[CONDENSED]["q1"] == pytest.approx((1 + 2 / math.log2(4)) / ideal)
    assert values["mrr@10"]["q1"] == pytest.approx(0.5)
    assert values["recall@100"]["q1"] == 1.0
    assert values["judged@10"]["q1"] == 0.75
    assert values[PRIMARY]["q2"] == 0.0  # the run found nothing
    assert "q3" not in values[PRIMARY]  # nothing relevant exists


def test_writers_are_averaged_before_needs():
    queries = [
        info("a", "n1", "rom_human", "w1"),
        info("b", "n1", "rom_human", "w2"),
        info("c", "n2", "rom_human", "w1"),
    ]
    needs = by_need({"a": 1.0, "b": 0.0, "c": 1.0}, queries)
    assert needs == {"rom_human": {"n1": 0.5, "n2": 1.0}}


def test_paired_keeps_shared_needs_in_order():
    a, b = paired({"n2": 2.0, "n1": 1.0, "n3": 3.0}, {"n1": 10.0, "n2": 20.0})
    assert (a.tolist(), b.tolist()) == ([1.0, 2.0], [10.0, 20.0])


def test_statistics():
    rng = np.random.default_rng(1)
    a = rng.normal(0.6, 0.1, 60)
    low, high = bootstrap_ci([a])
    assert low < a.mean() < high
    assert high - low == pytest.approx(2 * 1.96 * a.std() / math.sqrt(60), rel=0.1)
    assert paired_randomization(a, a) == 1.0
    assert paired_randomization(a, a - 0.1) < 0.001
    assert holm({"x": 0.01, "y": 0.04, "z": 0.03}) == pytest.approx(
        {"x": 0.03, "z": 0.06, "y": 0.06}
    )
    assert kendall_tau([1, 2, 3], [10, 20, 30]) == pytest.approx(1.0)


def test_derived_quantities():
    needs = [f"n{i}" for i in range(40)]
    ndcg = {
        name: {form: dict.fromkeys(needs, value) for form, value in forms.items()}
        for name, forms in {
            "base": {"dev": 0.8, "rom_human": 0.4, "rom_itrans": 0.2},
            "A": {"dev": 0.7, "rom_human": 0.6, "rom_itrans": 0.6},
        }.items()
    }
    gaps = {(r["system"], r["form"]): r["gap"] for r in gap_table(ndcg, ["base"])}
    assert gaps == {("base", "rom_human"): 0.4, ("base", "rom_itrans"): 0.6}

    proxy = {r["system"]: r["delta_proxy"] for r in proxy_table(ndcg)}
    assert proxy == {"base": 0.2, "A": 0.0}

    rows = {r["form"]: r for r in recovery_table(ndcg, ["A"], ["base"])}
    assert rows["rom_human"]["recovery"] == 0.5
    assert rows["dev"]["change"] == -0.1
    assert rows["dev"]["recovery"] == "n/a"
