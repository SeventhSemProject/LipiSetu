"""Snippets and the sentence-from-a-passage answer used when no generator is available."""

import re
from collections.abc import Sequence

from lipisetu.contracts import AnswerType, Passage
from lipisetu.pipeline.interfaces import Answer
from lipisetu.query import ProcessedQuery
from lipisetu.text import fold
from lipisetu.text.tokens import words

SNIPPET_CHARS = 300
_SENTENCE = re.compile(r"[^।?!\s][^।?!\n]*[।?!]?")


def query_terms(query: ProcessedQuery) -> set[str]:
    return set(words(fold(f"{query.normalized} {query.search_text}")))


def _match(sentence: str, terms: set[str]) -> int:
    """Total length of matched words, so a name counts for more than छ or को.

    A word also matches with an ending attached: नेपालको matches नेपाल.
    """
    found = {
        t
        for w in words(fold(sentence))
        for t in terms
        if w == t or (len(t) > 2 and w.startswith(t))
    }
    return sum(map(len, found))


def _best_sentence(text: str, terms: set[str]) -> re.Match[str] | None:
    return max(_SENTENCE.finditer(text), key=lambda s: _match(s[0], terms), default=None)


def snippet(text: str, terms: set[str]) -> str:
    """The part of a passage that starts at its best-matching sentence."""
    best = _best_sentence(text, terms)
    # Near the end of a passage, start earlier so the snippet is not very short.
    start = min(best.start() if best else 0, max(0, len(text) - SNIPPET_CHARS))
    while start and not text[start - 1].isspace():
        start -= 1
    part = text[start : start + SNIPPET_CHARS]
    if start + SNIPPET_CHARS < len(text):
        part = part.rsplit(" ", 1)[0] + " …"
    return ("… " if start else "") + part.strip()


class ExtractiveAnswerer:
    """Returns the sentence of the top passage that best matches the query."""

    def answer(self, query: ProcessedQuery, passages: Sequence[Passage]) -> Answer:
        if not passages:
            return Answer("यो प्रश्नसँग मिल्ने अनुच्छेद भेटिएन।", AnswerType.EXTRACTIVE, [])
        top = passages[0]
        best = _best_sentence(top.text, query_terms(query))
        text = (best[0] if best else top.text).strip()
        return Answer(f"{text} [1]", AnswerType.EXTRACTIVE, [top.pid])
