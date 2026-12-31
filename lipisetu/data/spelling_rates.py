"""How often each sound is spelled each way, from (Devanagari word, Roman spelling, count) rows.

The Devanagari word is cut into sounds. Each sound that people spell in several ways becomes a
choice in a pattern, and the Roman spelling shows which choice was made.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from functools import lru_cache

from lipisetu.data.noise import Sound, droppable_schwas, itrans_sounds

# Feature -> spellings, longest first where one starts with another.
CHOICES: dict[str, tuple[str, ...]] = {
    "छ": ("chh", "ch", "x"),
    "भ": ("bh", "v", "b"),
    "फ": ("ph", "f", "p"),
    "other aspirates (ख घ झ थ ध ठ ढ)": ("h kept", "h dropped"),
    "श ष": ("sh", "s"),
    "व": ("v", "w", "b", "o"),
    "आ": ("aa", "a"),
    "ई": ("ee", "ii", "i", "y"),
    "ऊ": ("oo", "uu", "u"),
    "chandrabindu": ("n", "m", ""),
    "silent schwa inside the word": ("a", ""),
    "silent schwa at the end": ("a", ""),
    "spoken schwa": ("ah", "a", ""),
}
ASPIRATES = "other aspirates (ख घ झ थ ध ठ ढ)"
_BY_KIND = {"छ": "छ", "भ": "भ", "फ": "फ", "श": "श ष", "ष": "श ष", "व": "व", "nasal": "chandrabindu"}
_LONG = {"aa": "आ", "ii": "ई", "uu": "ऊ"}
_FIXED = {"ch": "(?:ch|c)", "i": "(?:i|ee|y)", "u": "(?:u|oo)", "e": "(?:e|ey|ay|ae)", "y": "[yi]?"}


def _parts(sounds: list[Sound]) -> list[tuple[str | None, str]]:
    """(feature or None, pattern) for each sound."""
    parts: list[tuple[str | None, str]] = []
    inside, final = droppable_schwas(sounds)
    for i, sound in enumerate(sounds):
        feature = _BY_KIND.get(sound.kind)
        if sound.kind == "long":
            feature = _LONG[sound.text]
        elif sound.kind in set("खघझथधठढ"):
            parts.append((ASPIRATES, f"{sound.text[0]}h?"))
            continue
        elif sound.kind == "a" and i > 0:
            if i in final:
                feature = "silent schwa at the end"
            else:
                feature = "silent schwa inside the word" if i in inside else "spoken schwa"
        if feature:
            parts.append((feature, "|".join(CHOICES[feature])))
        else:
            parts.append((None, _FIXED.get(sound.text) or re.escape(sound.text)))
    return parts


@lru_cache(maxsize=50_000)
def _pattern(word: str) -> tuple[re.Pattern[str], tuple[str, ...]]:
    parts = _parts(itrans_sounds(word))
    features = tuple(feature for feature, _ in parts if feature)
    pattern = "".join(f"({p})" if feature else f"(?:{p})" for feature, p in parts)
    return re.compile(pattern), features


def spelled(word: str, roman: str) -> list[tuple[str, str]] | None:
    """The (feature, spelling) choices in one Roman spelling, or None if it does not line up."""
    pattern, features = _pattern(word)
    match = pattern.fullmatch(roman)
    if match is None:
        return None
    return [
        (f, ("h kept" if "h" in got else "h dropped") if f == ASPIRATES else got)
        for f, got in zip(features, match.groups(), strict=True)
    ]


def rates(rows: Iterable[tuple[str, str, int]]) -> dict:
    """Spelling shares per feature: over all typed words, and as a mean over different words."""
    typed: dict[str, Counter[str]] = defaultdict(Counter)
    per_word: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))
    total = lined_up = 0
    for word, roman, count in rows:
        total += count
        choices = spelled(word, roman)
        if choices is None:
            continue
        lined_up += count
        for feature, got in choices:
            typed[feature][got] += count
            per_word[feature][word][got] += count
    features = {}
    for feature, options in CHOICES.items():
        words = per_word[feature]
        if not words:
            continue
        n = typed[feature].total()
        features[feature] = {
            "typed_words": n,
            "different_words": len(words),
            "share_of_typed": {o: round(typed[feature][o] / n, 3) for o in options},
            "mean_over_words": {
                o: round(sum(c[o] / c.total() for c in words.values()) / len(words), 3)
                for o in options
            },
        }
    return {"typed_words": total, "lined_up": round(lined_up / total, 3), "features": features}
