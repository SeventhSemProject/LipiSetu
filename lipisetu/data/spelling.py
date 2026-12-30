"""Match Roman spellings typed by people to Devanagari words, and compare the two."""

import re

from lipisetu.data.romanize import itrans

_WORD = re.compile(r"[a-z]+")
_REPEATED = re.compile(r"(.)\1{2,}")

# Spellings that Nepali typists use for the same sound. Order matters.
_MERGE = (
    ("chh", "c"), ("ch", "c"), ("x", "c"), ("ksh", "ks"), ("kc", "ks"), ("sh", "s"),
    ("bh", "b"), ("v", "b"), ("w", "b"), ("ph", "p"), ("f", "p"), ("kh", "k"), ("q", "k"),
    ("gh", "g"), ("jh", "j"), ("z", "j"), ("th", "t"), ("dh", "d"), ("jn", "gy"), ("gn", "gy"),
)  # fmt: skip
_VOWELS = re.compile(r"[aeiou]+|(?<=.)y")
_DOUBLE = re.compile(r"(.)\1+")


def _words(text: str) -> frozenset[str]:
    return frozenset(text.split())


# Hindi words that are not Nepali, or are rare in Romanized Nepali. Two of them in one comment
# mark it as Hindi.
_HINDI = _words(
    "hai hain nahi nahin nhi kya kyu kyun mujhe tum tumhara tumhare mera meri mere aap apne apna "
    "aur bhi raha rahe rahi tha thi hoga karo karna kuch koi yeh ye woh wo sab bahut bohot accha "
    "ka ki ke se pe mein hum hamare iska uska jab tak liye wala wale gaya kiya hota hoti"
)
_NEPALI = _words(
    "cha chha xa chan chhan xan chaina chhaina xaina ko lai le ma ra pani yo tyo ho hoina "
    "bhayo vayo bhaeko vayeko vako bhanne vanne garne garnu huncha hunxa hunchha malai mero hamro "
    "timi timro tapai hajur kati kasto kina dherai ramro haru sanga ani aba yesto testo parxa "
    "garxa thiyo garyo lagyo dai didi bhai raixa rahexa chaiyo chahi"
)

# Common English words that would match an unrelated Nepali word (but -> बुट, base -> बसे).
_ENGLISH = _words(
    "of it in but so with from we he me be no up are am an at as is us if or on do to by my "
    "this that they them their there then than these those was were will would can could did "
    "does done had has have been being you your our out off not now how who why what when where "
    "which while also into over under after before again still just only even ever never very "
    "much more most some any all both each such same own too here every other because about "
    "keep base fall bat boot busy male men real well let get got give take make made come came "
    "go going see saw say said know think want need use used put good bad big old new first last "
    "one two like love best nice great her him his she"
)


def is_common_english(word: str) -> bool:
    return word in _ENGLISH


def roman_words(text: str) -> list[str]:
    """Lowercase a-z words. Letters repeated for emphasis are cut to one (ramrooo -> ramro)."""
    return [_REPEATED.sub(r"\1", w) for w in _WORD.findall(text.lower())]


def is_romanized_nepali(words: list[str]) -> bool:
    """At least two different Nepali marker words, and more of them than Hindi ones."""
    found = set(words)
    nepali, hindi = found & _NEPALI, found & _HINDI
    return len(nepali) >= 2 and len(hindi) < 2 and len(nepali) > len(hindi)


def skeleton(roman: str) -> str:
    """The consonants of a Roman word, with spellings of the same sound merged."""
    for old, new in _MERGE:
        roman = roman.replace(old, new)
    return _VOWELS.sub("", _DOUBLE.sub(r"\1", roman)).replace("m", "n")


def _last_vowel_fits(roman: str, plain: str) -> bool:
    """Whether the ending agrees: ramro cannot be राम्रा, and sune cannot be सुन."""
    roman = roman.rstrip("h") or roman
    last, target = roman[-1], plain[-1]
    if last not in "aeiouy":
        return target == "a" or target not in "aeiou"
    if last == "y":
        return target in "ie"
    return (
        last == target
        or (target == "i" and roman.endswith(("ee", "ae")))
        or (target == "u" and roman.endswith("oo"))
    )


def same_sounds(roman: str, devanagari: str) -> bool:
    """Whether a Roman spelling can stand for a Devanagari word.

    The consonants and the ending must agree, and the Roman word may not have more syllables
    than the Devanagari one (paro is not प्रो).
    """
    for word in {devanagari, devanagari.replace("ँ", "")}:  # chandrabindu is often not typed
        plain = itrans(word)
        if (
            plain
            and skeleton(roman) == skeleton(plain)
            and len(_VOWELS.findall(roman)) <= len(_VOWELS.findall(plain))
            and _last_vowel_fits(roman, plain)
        ):
            return True
    return False


def respellings(roman: str) -> list[str]:
    """The word, plus versions that IndicXlit knows: x as chh, and v or b as bh."""
    base = roman.replace("x", "chh")
    versions = [base]
    if base.startswith("v"):
        versions.append("bh" + base[1:])
    return versions
