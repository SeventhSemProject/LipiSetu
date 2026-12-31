"""Nepali answers with citations. Anything we cannot trust becomes an extractive answer."""

import logging
import re
import time
from collections.abc import Sequence
from typing import Protocol

from lipisetu.contracts import AnswerType, Passage
from lipisetu.pipeline.extractive import ExtractiveAnswerer
from lipisetu.pipeline.interfaces import Answer, Answerer
from lipisetu.query import ProcessedQuery
from lipisetu.rag.client import ChatClient
from lipisetu.rag.config import RagConfig, load_rag_config
from lipisetu.rag.prompt import NOT_FOUND, build_messages
from lipisetu.text import fold, normalize

log = logging.getLogger(__name__)

_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_CITATION = re.compile(r"\s*\[\s*([0-9०-९]+(?:\s*[,،]\s*[0-9०-९]+)*)\s*\]")
_THINKING = re.compile(r"<think>.*?(</think>|$)", re.S)
# Models often say in their own words that the answer is missing: "दिइएका अनुच्छेदहरूमा ...
# कुनै जानकारी छैन।" Only the first sentence counts.
_NOT_FOUND = re.compile("दिइएका अनुच्छेद[^।]*(जानकारी छैन|उल्लेख छैन|भेटिएन|पाइएन)")
_DEVANAGARI = re.compile("[\u0904-\u0939\u0958-\u0961]")
_LATIN = re.compile("[A-Za-z]")
_MIN_DEVANAGARI = 0.6


class Generator(Protocol):
    def complete(self, messages: Sequence[dict[str, str]]) -> str: ...


class Rejected(ValueError):
    """The reply breaks a rule, so it is not shown."""


def parse_reply(reply: str, pids: Sequence[str]) -> Answer:
    """Check a reply and write its citations as [1] [2]. Raises Rejected if it breaks a rule.

    Numbers of passages that were never shown are removed. A reply that says the answer is not in
    the passages is kept without a citation: a guessed sentence would be worse.
    """
    text = normalize(_THINKING.sub("", reply))
    if not text:
        raise Rejected("empty reply")
    if fold(NOT_FOUND).rstrip("।") in fold(text) or _NOT_FOUND.match(text):
        return Answer(NOT_FOUND, AnswerType.GENERATED, [])
    cited: dict[int, None] = {}

    def rewrite(match: re.Match[str]) -> str:
        numbers = [int(n) for n in re.findall(r"\d+", match[1].translate(_DIGITS))]
        valid = [n for n in dict.fromkeys(numbers) if 1 <= n <= len(pids)]
        cited.update(dict.fromkeys(valid))
        return "".join(f" [{n}]" for n in valid)

    text = _CITATION.sub(rewrite, text).strip()
    if not cited:
        raise Rejected("no passage is cited")
    nepali, latin = len(_DEVANAGARI.findall(text)), len(_LATIN.findall(text))
    if nepali == 0 or nepali / (nepali + latin) < _MIN_DEVANAGARI:
        raise Rejected("the reply is not in Devanagari")
    return Answer(text, AnswerType.GENERATED, [pids[n - 1] for n in cited])


class GroundedAnswerer:
    def __init__(self, generator: Generator, config: RagConfig) -> None:
        self._generator = generator
        self._config = config
        self._fallback = ExtractiveAnswerer()

    def answer(self, query: ProcessedQuery, passages: Sequence[Passage]) -> Answer:
        if not passages:
            return self._fallback.answer(query, passages)
        shown = passages[: self._config.top_k]
        start = time.perf_counter()
        try:
            messages = build_messages(query, shown, self._config.max_passage_chars)
            return parse_reply(self._generator.complete(messages), [p.pid for p in shown])
        except Exception as exc:  # whatever goes wrong, the demo must still answer
            seconds = time.perf_counter() - start
            log.warning("extractive answer after %.1f s: %s: %s", seconds, type(exc).__name__, exc)
            return self._fallback.answer(query, passages)


def load_answerer(config: RagConfig | None = None) -> Answerer:
    """The generator chosen in configs/rag.yaml, or sentences from the passages if there is none."""

    config = config or load_rag_config()
    if config.generator is None:
        return ExtractiveAnswerer()
    client = ChatClient(
        config.generators[config.generator], config.timeout_seconds, config.max_answer_tokens
    )
    return GroundedAnswerer(client, config)
