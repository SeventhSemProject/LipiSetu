"""One model per JSONL file format."""

from enum import StrEnum

from pydantic import AwareDatetime, Field, model_validator

from lipisetu.contracts.base import Contract, Id, Text


class QueryForm(StrEnum):
    DEV = "dev"
    ROM_HUMAN = "rom_human"
    CODEMIX = "codemix"
    ROM_ITRANS = "rom_itrans"
    ROM_UROMAN = "rom_uroman"


class QuerySource(StrEnum):
    HUMAN = "human"
    SYNTHETIC = "synthetic"


class TrainForm(StrEnum):
    """Training text is never human-typed, so it has its own, smaller set of forms."""

    DEV = "dev"
    ROM_ITRANS = "rom_itrans"
    ROM_UROMAN = "rom_uroman"


SYNTHETIC_FORMS = frozenset({QueryForm.ROM_ITRANS, QueryForm.ROM_UROMAN})


class Passage(Contract):
    """A line of passages.jsonl."""

    pid: Id
    title: Text
    text: Text
    url: str = Field(pattern=r"^https?://\S+$")
    wiki_revid: int = Field(ge=1)
    n_words: int = Field(ge=1)


class Need(Contract):
    """A line of needs.jsonl."""

    need_id: Id
    description_np: Text
    description_en: Text
    source_pid: Id
    topic: Text


class Query(Contract):
    """A line of queries.jsonl. writer_id is a pseudonym, or null for synthetic queries."""

    qid: Id
    need_id: Id
    form: QueryForm
    writer_id: Id | None
    text: Text
    source: QuerySource
    created_at: AwareDatetime

    @model_validator(mode="after")
    def _human_and_synthetic_never_mix(self) -> "Query":
        synthetic = self.source is QuerySource.SYNTHETIC
        if synthetic != (self.form in SYNTHETIC_FORMS):
            raise ValueError(f"form {self.form} cannot have source {self.source}")
        if synthetic and self.writer_id is not None:
            raise ValueError("a synthetic query must have writer_id null")
        if not synthetic and self.writer_id is None:
            raise ValueError("a human query needs a writer_id")
        return self


class TrainPair(Contract):
    """A line of train_pairs.jsonl. noise_ops lists the operations applied, in order."""

    query: Text
    pos_pid: Id
    form: TrainForm
    noise_ops: list[str]
    origin: Text
