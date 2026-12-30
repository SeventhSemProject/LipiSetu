"""TREC qrels and run lines."""

from pydantic import Field

from lipisetu.contracts.base import Contract, Id


class Qrel(Contract):
    """`need_id 0 pid grade`. Keyed by need, so every form of a need shares its judgements."""

    need_id: Id
    pid: Id
    grade: int = Field(ge=0, le=2)

    def to_line(self) -> str:
        return f"{self.need_id} 0 {self.pid} {self.grade}"


class RunLine(Contract):
    """`qid Q0 pid rank score run_name`. rank starts at 1."""

    qid: Id
    pid: Id
    rank: int = Field(ge=1)
    score: float = Field(allow_inf_nan=False)
    run_name: Id

    def to_line(self) -> str:
        return f"{self.qid} Q0 {self.pid} {self.rank} {self.score:.6f} {self.run_name}"


def _split(line: str, n_fields: int, marker: str) -> list[str]:
    fields = line.split()
    if len(fields) != n_fields:
        raise ValueError(f"expected {n_fields} fields, got {len(fields)}: {line!r}")
    if fields[1] != marker:
        raise ValueError(f"second field must be {marker}: {line!r}")
    return fields


def parse_qrel(line: str) -> Qrel:
    need_id, _, pid, grade = _split(line, 4, "0")
    return Qrel(need_id=need_id, pid=pid, grade=int(grade))


def parse_run_line(line: str) -> RunLine:
    qid, _, pid, rank, score, run_name = _split(line, 6, "Q0")
    return RunLine(qid=qid, pid=pid, rank=int(rank), score=float(score), run_name=run_name)
