"""The one Nepali normalizer. It has two levels.

normalize(text)  Repairs encoding and typing errors. The result is still correct Nepali, so
                 use it for text that is stored or shown.
fold(text)       normalize() plus rules that merge spelling variants. Use it only to compare
                 text (BM25 tokens, vocabulary lookups). Never show it.

Both are deterministic, and running either one twice gives the same result as running it once.
"""

import re
import unicodedata
from collections.abc import Callable, Collection
from typing import NamedTuple

VIRAMA = "\u094d"
NUKTA = "\u093c"
ZWNJ = "\u200c"
ZWJ = "\u200d"

_LETTER = "\u0904-\u0939\u0958-\u0961\u0972-\u097f"
_SIGN = "\u0900-\u0903\u093a-\u094f\u0955-\u0957\u0962\u0963"

# Vowels typed as two signs that only look like one letter, common in text converted from
# old Nepali fonts.
_SPLIT_VOWELS = {
    "\u0905\u093e\u0947": "\u0913",  # अ + ा + े -> ओ
    "\u0905\u093e\u0948": "\u0914",  # अ + ा + ै -> औ
    "\u0905\u093e": "\u0906",  # अ + ा -> आ
    "\u0905\u094b": "\u0913",  # अ + ो -> ओ
    "\u0905\u094c": "\u0914",  # अ + ौ -> औ
    "\u0906\u0947": "\u0913",  # आ + े -> ओ
    "\u0906\u0948": "\u0914",  # आ + ै -> औ
    "\u090f\u0947": "\u0910",  # ए + े -> ऐ
    "\u093e\u0947": "\u094b",  # ा + े -> ो
    "\u0947\u093e": "\u094b",  # े + ा -> ो
    "\u093e\u0948": "\u094c",  # ा + ै -> ौ
    "\u0948\u093e": "\u094c",  # ै + ा -> ौ
}
_SPLIT_VOWEL_RE = re.compile("|".join(sorted(_SPLIT_VOWELS, key=len, reverse=True)))

_NASAL_BEFORE_OWN_GROUP = re.compile("ङ्(?=[क-ङ])|ञ्(?=[च-ञ])|ण्(?=[ट-ण])|न्(?=[त-न])|म्(?=[प-म])")
_NUKTA_LETTERS = str.maketrans({"ऩ": "न", "ऱ": "र", "ऴ": "ळ", NUKTA: None})
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

_Replacement = str | Callable[[re.Match[str]], str]


class Change(NamedTuple):
    """How many places one rule changed."""

    rule: str
    count: int


class _Rule(NamedTuple):
    name: str
    pattern: re.Pattern[str]
    replacement: _Replacement


def _rule(name: str, pattern: str | re.Pattern[str], replacement: _Replacement) -> _Rule:
    return _Rule(name, re.compile(pattern), replacement)


_NORMALIZE_RULES = (
    # Zero-width space, word joiner, BOM, soft hyphen, direction marks, variation selectors.
    _rule(
        "invisible", "[\u00ad\u200b\u200e\u200f\u202a-\u202e\u2060-\u2064\ufe00-\ufe0f\ufeff]", ""
    ),
    # ऱ् is an old way to write the र् in गर्‍यो.
    _rule("eyelash_ra", f"\u0931{VIRAMA}{ZWJ}?", f"र{VIRAMA}{ZWJ}"),
    # ZWJ and ZWNJ change the letter shape only after a virama and before a letter.
    _rule(
        "stray_joiner", f"(?<!{VIRAMA})[{ZWNJ}{ZWJ}]+|[{ZWNJ}{ZWJ}]+(?![{_LETTER}{ZWNJ}{ZWJ}])", ""
    ),
    _rule("repeated_joiner", f"([{ZWNJ}{ZWJ}])[{ZWNJ}{ZWJ}]+", r"\1"),
    _rule("split_vowel", _SPLIT_VOWEL_RE, lambda m: _SPLIT_VOWELS[m[0]]),
    _rule("repeated_sign", f"([{_SIGN}])\\1+", r"\1"),
    # दु:ख typed with a colon. A colon at the end of a word stays a colon.
    _rule("colon_visarga", f"(?<=[{_LETTER}{_SIGN}]):(?=[{_LETTER}])", "ः"),
    _rule(
        "danda", f"॥|(?<=[{_LETTER}{_SIGN}०-९])(\\s?)\\|+(?=\\s|$)", lambda m: (m[1] or "") + "।"
    ),
    _rule("whitespace", r"\s+", lambda m: "\n" if "\n" in m[0] else " "),
)

_FOLD_RULES = (
    _rule("joiner", f"[{ZWNJ}{ZWJ}]", ""),
    _rule("nukta", f"[ऩऱऴ{NUKTA}]", lambda m: m[0].translate(_NUKTA_LETTERS)),
    _rule("chandrabindu", "ँ", "ं"),
    _rule("nasal", _NASAL_BEFORE_OWN_GROUP, "ं"),
    _rule("visarga", "ः", ""),
    _rule("final_virama", f"{VIRAMA}(?![{_LETTER}])", ""),
    _rule("digits", "[०-९]", lambda m: m[0].translate(_DIGITS)),
)

FOLD_RULE_NAMES = tuple(rule.name for rule in _FOLD_RULES) + ("lowercase",)


def _apply(text: str, rules: Collection[_Rule], log: dict[str, int]) -> str:
    for name, pattern, replacement in rules:
        changed = 0

        def replace(match: re.Match[str], replacement: _Replacement = replacement) -> str:
            nonlocal changed
            new = replacement(match) if callable(replacement) else match.expand(replacement)
            changed += new != match[0]
            return new

        text = pattern.sub(replace, text)
        if changed:
            log[name] = log.get(name, 0) + changed
    return text


def _normalize(text: str, log: dict[str, int]) -> str:
    # One rule can expose work for an earlier one, so repeat until nothing changes. Every rule
    # shortens the text or moves it to its final form, so this always ends.
    while True:
        before = text
        text = unicodedata.normalize("NFC", text)
        if text != before:
            log["nfc"] = log.get("nfc", 0) + 1
        text = _apply(text, _NORMALIZE_RULES, log).strip()
        if text == before:
            return text


def _changes(log: dict[str, int]) -> list[Change]:
    return [Change(rule, count) for rule, count in log.items()]


def normalize_with_log(text: str) -> tuple[str, list[Change]]:
    """normalize() plus the rules that changed something. nfc counts passes, not places."""
    log: dict[str, int] = {}
    return _normalize(text, log), _changes(log)


def normalize(text: str) -> str:
    """Clean text that will be stored or shown. Line breaks are kept."""
    return _normalize(text, {})


def fold_with_log(text: str, skip: Collection[str] = ()) -> tuple[str, list[Change]]:
    """fold() plus the rules that changed something. skip turns off rules by name."""
    unknown = set(skip) - set(FOLD_RULE_NAMES)
    if unknown:
        raise ValueError(f"unknown fold rules: {sorted(unknown)}")
    rules = [rule for rule in _FOLD_RULES if rule.name not in skip]
    log: dict[str, int] = {}
    while True:  # repeated for the same reason as in _normalize
        before = text
        text = _apply(_normalize(text, log), rules, log)
        if "lowercase" not in skip and text != text.lower():
            text = text.lower()
            log["lowercase"] = 1
        if text == before:
            break
    return text, _changes(log)


def fold(text: str, skip: Collection[str] = ()) -> str:
    """Merge spelling variants for matching. Never show the result."""
    return fold_with_log(text, skip)[0]
