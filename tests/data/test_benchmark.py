from collections import Counter

import pytest

pytest.importorskip("uroman")

from lipisetu.contracts import Query
from lipisetu.data.benchmark import (
    assign_writers,
    cohen_kappa,
    final_grades,
    judging_tasks,
    merge_pools,
    synthetic_queries,
)

NEEDS = [f"n{i}" for i in range(120)]
WRITERS = ["w1", "w2", "w3", "w4", "w5"]


def test_writer_plan():
    drafted = {"n0": "w1", "n1": "w2"}
    plan = assign_writers(NEEDS, WRITERS, drafted, seed=1)
    for need in NEEDS:
        rows = [(form, writer) for n, form, writer in plan if n == need]
        assert Counter(f for f, _ in rows) == {"dev": 1, "rom_human": 2, "codemix": 1}
        assert len({w for _, w in rows}) == 4
        assert drafted.get(need) not in {w for _, w in rows}
    total = Counter(w for _, _, w in plan)
    assert max(total.values()) - min(total.values()) <= 2
    for form in ("dev", "rom_human", "codemix"):
        per_writer = Counter(w for _, f, w in plan if f == form)
        assert max(per_writer.values()) - min(per_writer.values()) <= 6


def test_writer_plan_needs_enough_people():
    with pytest.raises(ValueError, match="writers"):
        assign_writers(["n0"], WRITERS[:4], {"n0": "w1"}, seed=1)


def test_synthetic_queries_come_only_from_devanagari_ones():
    common = {"need_id": "n1", "writer_id": "w1", "source": "human"}
    time = "2027-01-05T10:00:00+05:45"
    human = [
        Query(qid="q1", form="dev", text="यो के हो?", created_at=time, **common),
        Query(qid="q2", form="rom_human", text="yo k ho", created_at=time, **common),
    ]
    made = synthetic_queries(human)
    assert [(q.qid, q.form, q.source) for q in made] == [
        ("q1-itrans", "rom_itrans", "synthetic"),
        ("q1-uroman", "rom_uroman", "synthetic"),
    ]


def test_pools_merge_runs_and_forms():
    runs = [[("q1", "a", 1), ("q1", "b", 11)], [("q2", "c", 2), ("q2", "a", 3)]]
    assert merge_pools(runs, {"q1": "n1", "q2": "n1"}, depth=10) == {"n1": ["a", "c"]}


def test_judging_tasks():
    pools = {f"n{i}": [f"p{j}" for j in range(20)] for i in range(10)}
    tasks = judging_tasks(pools, ["j1", "j2", "j3"], 0.2, seed=1)
    pairs = Counter((n, p) for _, n, p in tasks)
    assert len(pairs) == 200
    assert Counter(pairs.values()) == {1: 160, 2: 40}
    assert len(set(tasks)) == len(tasks)


def test_kappa():
    assert cohen_kappa([(0, 0), (1, 1), (2, 2)]) == 1
    assert cohen_kappa([(0, 0), (0, 1), (1, 0), (1, 1)]) == 0
    assert cohen_kappa([(1, 1), (1, 1)]) is None
    assert cohen_kappa([]) is None


def test_disagreements_wait_until_people_settle_them():
    rows = [("j1", "n", "a", 2), ("j2", "n", "a", 2), ("j1", "n", "b", 0), ("j2", "n", "b", 1)]
    final, doubles, open_pairs = final_grades(rows, {})
    assert final == {("n", "a"): 2} and open_pairs == [("n", "b")]
    assert doubles == [(2, 2), (0, 1)]
    final, _, open_pairs = final_grades(rows, {("n", "b"): 1})
    assert final["n", "b"] == 1 and open_pairs == []
