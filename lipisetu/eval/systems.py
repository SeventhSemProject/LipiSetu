"""Every system we score, by run name.

Baselines    bm25-raw, bm25-stem, bm25-char4, and one per dense model
Methods      A (the demo's settings), B (once a model is confirmed), C = A + B,
             C-base = A + the base dense model on the typed query, C-typed = C-base + plain
             BM25, dense-translit = the base dense model on the transliterated query,
             C-translit = A + dense-translit (the demo's method C while B has no model)
Ablations    A with one setting changed
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from lipisetu.pipeline.interfaces import Retriever
from lipisetu.query import EnglishPolicy, load_query_config
from lipisetu.retrieval.loading import Library
from lipisetu.text.normalize import FOLD_RULE_NAMES


@dataclass(frozen=True)
class System:
    name: str
    group: str
    """baselines, methods or ablations"""
    build: Callable[[Library], Retriever]
    query: dict[str, object] = field(default_factory=dict)
    """Changes to configs/query.yaml."""


def systems(library: Library) -> list[System]:
    config = library.config
    default, dense = config.bm25.default, config.dense

    def a(lib: Library, analyzer: str = default, skip: tuple[str, ...] = ()) -> Retriever:
        return lib.bm25(analyzer, transliterated=True, skip=skip)

    found = [
        System(f"bm25-{x}", "baselines", lambda lib, x=x: lib.bm25(x, transliterated=False))
        for x in config.bm25.analyzers
    ]
    found += [
        System(name, "baselines", lambda lib, name=name: lib.dense(name))
        for name in dense.models
        if name != dense.method_b
    ]
    found += [
        System("A", "methods", a),
        System("C-base", "methods", lambda lib: lib.fuse(a(lib), lib.dense(dense.default))),
        System("dense-translit", "methods", lambda lib: lib.dense(dense.default, True)),
        System(
            "C-translit", "methods", lambda lib: lib.fuse(a(lib), lib.dense(dense.default, True))
        ),
        System(
            "C-typed",
            "methods",
            lambda lib: lib.fuse(
                a(lib), lib.dense(dense.default), lib.bm25(default, transliterated=False)
            ),
        ),
    ]
    if dense.method_b:
        model = dense.method_b
        found += [
            System("B", "methods", lambda lib: lib.dense(model)),
            System("C", "methods", lambda lib: lib.fuse(a(lib), lib.dense(model))),
        ]

    usual = load_query_config()
    found += [
        System(f"A-{x}", "ablations", lambda lib, x=x: a(lib, x))
        for x in config.bm25.analyzers
        if x != default
    ]
    found += [
        System(f"A-top{k}", "ablations", a, {"top_k": k}) for k in (1, 3, 5) if k != usual.top_k
    ]
    found += [
        System(f"A-english-{p}", "ablations", a, {"english_policy": p})
        for p in EnglishPolicy
        if p is not usual.english_policy
    ]
    # Off as far as BM25 can turn it off: passages and queries still go through normalize().
    found.append(System("A-nofold", "ablations", lambda lib: a(lib, skip=FOLD_RULE_NAMES)))
    return found
