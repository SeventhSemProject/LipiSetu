"""Steps between the human work on the benchmark: writer plan, synthetic queries, judging pools."""

import random
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence

from lipisetu.contracts import Query

# Every need gets these. Four different people, so nobody sees their own wording twice.
WRITER_FORMS = ("dev", "rom_human", "rom_human", "codemix")


def assign_writers(
    need_ids: Sequence[str], writers: Sequence[str], drafted_by: Mapping[str, str], seed: int
) -> list[tuple[str, str, str]]:
    """(need_id, form, writer_id) rows. Nobody writes for a need they drafted, and the work is
    spread evenly over writers, in total and per form."""
    rng = random.Random(seed)
    total: Counter[str] = Counter()
    per_form: Counter[tuple[str, str]] = Counter()
    rows = []
    for need_id in need_ids:
        free = [w for w in writers if w != drafted_by.get(need_id)]
        if len(free) < len(WRITER_FORMS):
            raise ValueError(f"{need_id}: needs {len(WRITER_FORMS)} writers, has {len(free)}")
        for form in WRITER_FORMS:
            writer = min(free, key=lambda w: (per_form[form, w] + total[w], rng.random()))
            free.remove(writer)
            total[writer] += 1
            per_form[form, writer] += 1
            rows.append((need_id, form, writer))
    return rows


def synthetic_queries(queries: Iterable[Query]) -> list[Query]:
    """The ITRANS and uroman versions of every human Devanagari query."""
    from lipisetu.data.romanize import ROMANIZERS  # needs the `data` packages

    return [
        Query(
            qid=f"{query.qid}-{form.removeprefix('rom_')}",
            need_id=query.need_id,
            form=form,
            writer_id=None,
            text=romanize(query.text),
            source="synthetic",
            created_at=query.created_at,
        )
        for query in queries
        if query.form == "dev"
        for form, romanize in ROMANIZERS.items()
    ]


def merge_pools(
    runs: Iterable[Iterable[tuple[str, str, int]]], need_of: Mapping[str, str], depth: int
) -> dict[str, list[str]]:
    """need_id -> pids found in the top `depth` of any run, for any form of its query.

    Each run gives (qid, pid, rank). The order is by pid, so it says nothing about the systems.
    """
    pools: dict[str, set[str]] = defaultdict(set)
    for run in runs:
        for qid, pid, rank in run:
            if rank <= depth:
                pools[need_of[qid]].add(pid)
    return {need_id: sorted(pids) for need_id, pids in sorted(pools.items())}


def judging_tasks(
    pools: Mapping[str, Sequence[str]], judges: Sequence[str], double_share: float, seed: int
) -> list[tuple[str, str, str]]:
    """(judge_id, need_id, pid) rows. One judge takes a whole need. A random share of all pairs
    goes to a second judge as well. Passages are shuffled within a need."""
    rng = random.Random(seed)
    pairs = [(need_id, pid) for need_id, pids in pools.items() for pid in pids]
    doubled = set(rng.sample(pairs, round(double_share * len(pairs))))
    load: Counter[str] = Counter()
    rows = []
    for need_id, pids in pools.items():
        order = list(pids)
        rng.shuffle(order)
        judge = min(judges, key=lambda j: (load[j], j))
        load[judge] += len(order)
        rows += [(judge, need_id, pid) for pid in order]
        second = [pid for pid in order if (need_id, pid) in doubled]
        if second:
            other = min((j for j in judges if j != judge), key=lambda j: (load[j], j))
            load[other] += len(second)
            rows += [(other, need_id, pid) for pid in second]
    return rows


def cohen_kappa(pairs: Sequence[tuple[int, int]]) -> float | None:
    """Unweighted kappa for (grade, grade) pairs. None if it is undefined."""
    n = len(pairs)
    first, second = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(first[g] * second[g] for g in first) / n**2 if n else 1
    if chance == 1:
        return None
    return (sum(a == b for a, b in pairs) / n - chance) / (1 - chance)


def final_grades(
    judgements: Iterable[tuple[str, str, str, int]], settled: Mapping[tuple[str, str], int]
) -> tuple[dict[tuple[str, str], int], list[tuple[int, int]], list[tuple[str, str]]]:
    """From (judge_id, need_id, pid, grade) rows: the final grades, the double-judged grade
    pairs, and the disagreements that nobody has settled yet. `settled` holds agreed grades."""
    grades: dict[tuple[str, str], dict[str, int]] = defaultdict(dict)
    for judge, need_id, pid, grade in judgements:
        grades[need_id, pid][judge] = grade
    final, doubles, open_pairs = {}, [], []
    for pair, by_judge in sorted(grades.items()):
        values = [by_judge[j] for j in sorted(by_judge)]
        if len(values) > 2:
            raise ValueError(f"{pair}: more than two judges")
        if len(values) == 2:
            doubles.append((values[0], values[1]))
        if len(set(values)) == 1:
            final[pair] = values[0]
        elif pair in settled:
            final[pair] = settled[pair]
        else:
            open_pairs.append(pair)
    return final, doubles, open_pairs
