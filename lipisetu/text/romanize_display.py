"""Rule-based Devanagari -> readable Roman text for the "Show in Roman script" toggle.

Unwritten vowels (schwas) that are silent in speech are removed first, then the
indic-transliteration library writes ITRANS, then ITRANS symbols become everyday spellings.
No LLM. The result is for reading only; it is never searched.
"""

import re

from indic_transliteration import sanscript

from lipisetu.text.normalize import NUKTA, VIRAMA, fold, normalize

_CONSONANT = "क-ह"
# One written syllable: a consonant cluster with its vowel sign, or a vowel, plus nasal marks.
_SYLLABLE = re.compile(
    f"(?P<onset>(?:[{_CONSONANT}]{NUKTA}?{VIRAMA})*[{_CONSONANT}]{NUKTA}?)"
    f"(?P<vowel>[ा-ौॢॣ]|{VIRAMA})?(?P<mark>[ऀ-ः]*)"
    "|(?P<initial>[ऄ-औॠॡॲ])(?P<initial_mark>[ऀ-ः]*)"
)
_DEVANAGARI_WORD = re.compile("[\u0900-\u0963\u0971-\u097f]+")
# Case markers that attach to a word: the schwa before them is silent (घरमा -> gharma).
_SUFFIXES = ("मा", "का")

# Names whose usual Roman spelling does not follow the rules. Endings may follow them.
_EXCEPTIONS = {"काठमाडौं": "kathmandau"}
_WORD_EXCEPTIONS = {"तर": "tara"}

# Vowels used only in English words (ऑफिस), and accent marks, which have
# no everyday Roman spelling.
_ENGLISH_VOWELS = str.maketrans("ऑॉऍॅऎॆऒॊ", "ओोएेएेओो", "॒॑॓॔ॕॖॗ")

# ITRANS -> everyday spelling, longest first. Vowel length is handled separately.
_READABLE = (
    ("j~n", "gy"),
    ("kSh", "ksh"),
    ("RRi", "ri"),
    ("RRI", "ri"),
    ("LLi", "li"),
    ("Ch", "chh"),
    ("Sh", "sh"),
    ("~Ng", "ng"),
    ("~Nk", "nk"),
    ("~N", "ng"),
    ("~n", "n"),
    (".N", "n"),
    ("H", ""),
    ("T", "t"),
    ("D", "d"),
    ("N", "n"),
    ("L", "l"),
)
_LONG_VOWELS = {"A": "aa", "I": "ii", "U": "uu"}


def _is_loan_end(cluster: str) -> bool:
    """स्ट, न्ट and similar at the end of English words have no vowel (एभरेस्ट, कोर्ट)."""
    return cluster[0] in "सनणरलफ" and cluster[1:] == VIRAMA + "ट"


def _drop_silent_schwas(word: str) -> str:
    """Add a virama wherever the unwritten vowel is not spoken."""
    syllables = list(_SYLLABLE.finditer(word))
    if len(syllables) < 2 or "".join(s[0] for s in syllables) != word:
        return word

    def has_schwa(i: int) -> bool:
        return bool(syllables[i]["onset"]) and not syllables[i]["vowel"]

    silent: set[int] = set()

    def spoken(i: int) -> bool:
        return i not in silent and syllables[i]["vowel"] != VIRAMA

    last = len(syllables) - 1
    for i in range(last, 0, -1):
        # A schwa stays after a cluster (धर्म -> dharma), with a nasal, or without a vowel before.
        if (
            not has_schwa(i)
            or syllables[i]["mark"]
            or (
                VIRAMA in syllables[i]["onset"]
                and not (i == last and _is_loan_end(syllables[i][0]))
            )
            or not spoken(i - 1)
            or re.search("[ंः]", syllables[i - 1]["mark"] or "")
        ):
            continue
        if i == last:
            # Kept in verbs (गर्दछ -> gardachha) and after i + y (राष्ट्रिय -> rashtriya).
            after_i = syllables[i]["onset"] == "य" and syllables[i - 1]["vowel"] in ("ि", "ी")
            if syllables[i]["onset"] != "छ" and not after_i:
                silent.add(i)
            continue
        if VIRAMA in (syllables[i - 1]["onset"] or ""):  # राष्ट्रपति -> rashtrapati
            continue
        following = syllables[i + 1]
        if not following["onset"] or VIRAMA in following["onset"] or not spoken(i + 1):
            continue
        # घटना -> ghatana, but घरमा -> gharma.
        ends_in_long_a = i + 1 == last and following["vowel"] == "ा"
        if not (ends_in_long_a and following[0] not in _SUFFIXES):
            silent.add(i)
    return "".join(s[0] + (VIRAMA if i in silent else "") for i, s in enumerate(syllables))


def _word_to_roman(word: str, long_vowels: bool) -> str:
    if word in _WORD_EXCEPTIONS:
        return _WORD_EXCEPTIONS[word]
    folded = fold(word)
    for native, roman in _EXCEPTIONS.items():
        if folded.startswith(native):
            rest = folded[len(native) :]
            return roman + (_word_to_roman(rest, long_vowels) if rest else "")

    text = sanscript.transliterate(
        _drop_silent_schwas(word), sanscript.DEVANAGARI, sanscript.ITRANS
    )
    text = re.sub("M(?=[pbm])", "m", text)
    text = re.sub("M(?=h)", "ng", text).replace("M", "n")
    for itrans, readable in _READABLE:
        text = text.replace(itrans, readable)
    text = re.sub("(?<=[a-z])(?<![aeiounr])v", "w", text)
    for itrans, long in _LONG_VOWELS.items():
        text = text.replace(itrans, long if long_vowels else long[0])
    return text.lower()


def to_roman(devanagari_text: str, *, long_vowels: bool = False) -> str:
    """Romanize the Devanagari words; everything else stays, except । -> . and the digits.

    long_vowels=True writes aa, ii and uu for long vowels.
    """
    text = normalize(devanagari_text).replace("\u200c", "").replace("\u200d", "")
    text = text.translate(_ENGLISH_VOWELS)
    text = _DEVANAGARI_WORD.sub(lambda m: _word_to_roman(m[0], long_vowels), text)
    text = re.sub(r"\s*।", ".", text)
    return text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
