"""Machine romanization of Devanagari: ITRANS and uroman. Deterministic.

These are the synthetic query forms rom_itrans and rom_uroman. Text that is already in Latin
script is left as it is.
"""

import re
from collections.abc import Callable
from functools import lru_cache

import uroman
from indic_transliteration import sanscript

_DEVANAGARI_RUN = re.compile(r"[\u0900-\u097f\u200c\u200d]+")
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
# Signs that sanscript or uroman would leave in the output: joiners, avagraha, English-loan vowels.
_SIMPLIFY = str.maketrans(
    {"\u200c": None, "\u200d": None, "ऽ": None, "ऑ": "ओ", "ॉ": "ो", "ऍ": "ए", "ॅ": "े"}
)
_DANDA = re.compile(r"\s*[।॥]+")


@lru_cache(maxsize=1)
def _uroman() -> uroman.Uroman:
    return uroman.Uroman()


def itrans_raw(text: str) -> str:
    """ITRANS with its original capitals and marks: छ is Ch, आ is A, chandrabindu is .N."""

    def convert(match: re.Match[str]) -> str:
        run = match[0].translate(_SIMPLIFY)
        return sanscript.transliterate(run, sanscript.DEVANAGARI, sanscript.ITRANS)

    return _DEVANAGARI_RUN.sub(convert, _DANDA.sub(".", text).translate(_DIGITS))


# ITRANS marks that nobody types in a search box: ~N ~n .N .D .Dh .a RRi {}.
_ITRANS_PLAIN = (
    (re.compile(r"R\^i|RRi"), "ri"),
    (re.compile(r"R\^I|RRI"), "ri"),
    (re.compile(r"~N"), "n"),
    (re.compile(r"~n"), "n"),
    (re.compile(r"\.(?=[NDnm])"), ""),
)


def itrans_plain(raw: str) -> str:
    """Lowercase one raw ITRANS word and spell out its special marks in plain letters."""
    for pattern, plain in _ITRANS_PLAIN:
        raw = pattern.sub(plain, raw)
    return raw.lower()


def itrans(text: str) -> str:
    """The rom_itrans form: lowercased ITRANS in plain a-z. सगरमाथा कति -> sagaramatha kati."""

    def convert(match: re.Match[str]) -> str:
        return itrans_plain(itrans_raw(match[0]))

    return _DEVANAGARI_RUN.sub(convert, _DANDA.sub(".", text).translate(_DIGITS)).lower()


@lru_cache(maxsize=200_000)
def _uroman_word(word: str) -> str:
    return _uroman().romanize_string(word, lcode="nep")


def uroman_raw(text: str) -> str:
    return _DEVANAGARI_RUN.sub(
        lambda m: _uroman_word(m[0].translate(_SIMPLIFY)), _DANDA.sub(".", text).translate(_DIGITS)
    )


def uroman_form(text: str) -> str:
    """The rom_uroman form, lowercased. सगरमाथा कति -> sagaramaathaa kati."""
    return uroman_raw(text).lower()


ROMANIZERS: dict[str, Callable[[str], str]] = {"rom_itrans": itrans, "rom_uroman": uroman_form}
