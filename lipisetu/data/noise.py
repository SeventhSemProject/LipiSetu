"""Turn machine romanization into spellings closer to what people type.

A word is first cut into sounds, because the same letters mean different things in the two
schemes: "ch" is च in ITRANS but छ in uroman. Each rule then changes the spelling of some sounds.
A word can instead be replaced by a spelling people really used, from the variant lexicon.

All randomness comes from the generator's seed, so the same input order gives the same output.
"""

import random
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

from lipisetu.data.romanize import itrans_plain, itrans_raw, uroman_raw
from lipisetu.text.normalize import fold

CONFIG = Path("configs/noise.yaml")
LEXICON = Path("data/lexicon/roman_variants.tsv")
REAL_VARIANT = "real_variant"

_DEVANAGARI_WORD = re.compile(r"[\u0900-\u0963\u0971-\u097f\u200c\u200d]+")


@dataclass
class Sound:
    """One sound: what it is, and how it is spelled so far."""

    kind: str
    text: str


# (raw spelling, kind, plain spelling). Longest first. A kind is a Devanagari letter, "a" for the
# inherent vowel, "long" for a long vowel, "nasal" for chandrabindu/anusvara, or "" for the rest.
_ITRANS_SOUNDS = (
    ("kSh", "क्ष", "ksh"), ("j~n", "ज्ञ", "gy"), ("RRi", "", "ri"), ("Ch", "छ", "chh"),
    ("ch", "", "ch"), ("kh", "ख", "kh"), ("gh", "घ", "gh"), ("jh", "झ", "jh"), ("Th", "ठ", "th"),
    ("Dh", "ढ", "dh"), ("th", "थ", "th"), ("dh", "ध", "dh"), ("ph", "फ", "ph"), ("bh", "भ", "bh"),
    ("Sh", "ष", "sh"), ("sh", "श", "sh"), ("~N", "", "n"), ("~n", "", "n"), (".N", "nasal", "n"),
    ("ai", "", "ai"), ("au", "", "au"), ("A", "long", "aa"), ("I", "long", "ii"),
    ("U", "long", "uu"), ("T", "ट", "t"), ("D", "ड", "d"), ("N", "ण", "n"), ("v", "व", "v"),
    ("a", "a", "a"),
)  # fmt: skip
_UROMAN_SOUNDS = (
    ("kss", "क्ष", "ksh"), ("jny", "ज्ञ", "gy"), ("tth", "ठ", "tth"), ("ddh", "ढ", "ddh"),
    ("ch", "छ", "chh"), ("kh", "ख", "kh"), ("gh", "घ", "gh"), ("jh", "झ", "jh"),
    ("th", "थ", "th"), ("dh", "ध", "dh"), ("ph", "फ", "ph"), ("bh", "भ", "bh"), ("sh", "श", "sh"),
    ("ss", "ष", "sh"), ("tt", "ट", "tt"), ("dd", "ड", "dd"), ("nn", "ण", "nn"), ("c", "", "ch"),
    ("N", "nasal", "n"), ("aa", "long", "aa"), ("ii", "long", "ii"), ("uu", "long", "uu"),
    ("ai", "", "ai"), ("au", "", "au"), ("v", "व", "v"), ("a", "a", "a"),
)  # fmt: skip


def _cutter(sounds) -> Callable[[str], list[Sound]]:
    table = {raw: (kind, plain) for raw, kind, plain in sounds}
    pattern = re.compile(
        "|".join(map(re.escape, sorted(table, key=len, reverse=True))) + "|.", re.S
    )

    def cut(raw: str) -> list[Sound]:
        return [Sound(*table.get(m[0], ("", m[0]))) for m in pattern.finditer(raw)]

    return cut


_cut_itrans = _cutter(_ITRANS_SOUNDS)


def itrans_sounds(word: str) -> list[Sound]:
    """The sounds of a Devanagari word, from its ITRANS spelling."""
    return _cut_itrans(itrans_raw(word))


# form -> (raw romanizer for one word, cutter, function that gives the clean form of a raw word)
_SCHEMES = {
    "rom_itrans": (itrans_raw, _cut_itrans, itrans_plain),
    "rom_uroman": (uroman_raw, _cutter(_UROMAN_SOUNDS), str.lower),
}

# Before noise, chandrabindu becomes a capital N (uroman would write m, like म) and ृ becomes ri
# (uroman would write only r).
_FOR_UROMAN = str.maketrans({"ँ": "N", "ृ": "्रि"})

_VOWEL_KINDS = {"a", "long"}
_ASPIRATES = {"ख", "घ", "झ", "ठ", "ढ", "थ", "ध", "फ", "भ"}


def _is_vowel(sound: Sound) -> bool:
    return sound.kind in _VOWEL_KINDS or sound.text[:1].lower() in "aeiou"


def _drop_final_schwa(sounds: list[Sound]) -> list[Sound]:
    # nepala -> nepal. The schwa is spoken, so it stays, in one-syllable words (ma, chha), after
    # a cluster (krishna) and in negative verbs (chhaina, bhaena).
    if len(sounds) < 4 or sounds[-1].kind != "a" or not _is_vowel(sounds[-3]):
        return sounds
    if sounds[-2].text == "n" and sounds[-3].text in {"ai", "e"}:
        return sounds
    return sounds[:-1]


def _drop_medial_schwa(sounds: list[Sound]) -> list[Sound]:
    # Vowel, consonant, schwa, consonant, vowel: sagaramatha -> sagarmatha. Right to left, so
    # two neighbouring schwas are not both dropped.
    out = list(sounds)
    i = len(out) - 3
    while i >= 2:
        if (
            out[i].kind == "a"
            and not _is_vowel(out[i - 1])
            and _is_vowel(out[i - 2])
            and not _is_vowel(out[i + 1])
            and _is_vowel(out[i + 2])
        ):
            del out[i]
            i -= 1
        i -= 1
    return out


def droppable_schwas(sounds: list[Sound]) -> tuple[set[int], set[int]]:
    """Positions of the schwas the two rules can drop: inside the word, and at the end."""
    final = {len(sounds) - 1} if len(_drop_final_schwa(sounds)) < len(sounds) else set()
    kept = {id(s) for s in _drop_medial_schwa(sounds)}
    return {i for i, s in enumerate(sounds) if id(s) not in kept}, final


def _respell(kinds: set[str], change: Callable[[str], str]) -> Callable[[list[Sound]], list[Sound]]:
    def op(sounds: list[Sound]) -> list[Sound]:
        return [Sound(s.kind, change(s.text)) if s.kind in kinds else s for s in sounds]

    return op


# Order matters: schwa rules need the original sounds. chh_to_x and v_for_bh must run before the
# rules that would turn chh into ch, or bh into b.
_OPS: dict[str, Callable[[list[Sound]], list[Sound]]] = {
    "drop_final_schwa": _drop_final_schwa,
    "drop_medial_schwa": _drop_medial_schwa,
    "merge_vowel_length": _respell({"long"}, lambda t: t[0]),
    "chh_to_x": _respell({"छ"}, lambda t: "x"),
    "chh_to_ch": _respell({"छ"}, lambda t: "ch" if t == "chh" else t),
    "v_for_bh": _respell({"भ"}, lambda t: "v"),
    "f_for_ph": _respell({"फ"}, lambda t: "f"),
    "remove_aspiration": _respell(_ASPIRATES, lambda t: t.removesuffix("h")),
    "merge_retroflex": _respell(
        {"ट", "ठ", "ड", "ढ", "ण"}, lambda t: t[1:] if t[:2] in {"tt", "dd", "nn"} else t
    ),
    "s_for_sh": _respell({"श", "ष"}, lambda t: "s"),
    "w_for_v": _respell({"व"}, lambda t: "w"),
    "b_for_v": _respell({"व"}, lambda t: "b" if t == "v" else t),
    "drop_nasal": lambda sounds: [s for s in sounds if s.kind != "nasal"],
}
OP_NAMES = (*_OPS, REAL_VARIANT)


@dataclass(frozen=True)
class NoisyText:
    text: str
    noise_ops: list[str]


def load_variants(path: Path = LEXICON) -> dict[str, tuple[list[str], list[int]]]:
    """Read the lexicon: folded Devanagari word -> (Roman spellings, how often each was seen)."""
    variants: dict[str, tuple[list[str], list[int]]] = {}
    with path.open(encoding="utf-8") as lines:
        next(lines)
        for line in lines:
            word, roman, count = line.rstrip("\n").split("\t")[:3]
            spellings, counts = variants.setdefault(fold(word), ([], []))
            spellings.append(roman)
            counts.append(int(count))
    return variants


class NoiseGenerator:
    def __init__(
        self,
        probabilities: Mapping[str, float],
        real_variant: float = 0.0,
        variants: Mapping[str, tuple[Sequence[str], Sequence[int]]] | None = None,
        seed: int = 0,
    ) -> None:
        unknown = set(probabilities) - set(_OPS)
        if unknown:
            raise ValueError(f"unknown noise operations: {sorted(unknown)}")
        for name, p in {**probabilities, REAL_VARIANT: real_variant}.items():
            if not 0 <= p <= 1:
                raise ValueError(f"{name}: {p} is not a probability")
        self.probabilities = dict(probabilities)
        self.real_variant = real_variant
        self.variants = variants or {}
        self._rng = random.Random(seed)

    @classmethod
    def from_config(cls, config: Path = CONFIG, lexicon: Path = LEXICON) -> "NoiseGenerator":
        settings = yaml.safe_load(config.read_text(encoding="utf-8"))
        return cls(
            settings["ops"],
            settings["real_variant"],
            load_variants(lexicon) if settings["real_variant"] else None,
            settings["seed"],
        )

    def _word(self, word: str, form: str) -> tuple[str, list[str]]:
        romanize, cut, clean = _SCHEMES[form]
        variant = self.variants.get(fold(word)) if self.variants else None
        if variant and self._rng.random() < self.real_variant:
            spellings, counts = variant
            return self._rng.choices(spellings, counts)[0], [REAL_VARIANT]
        # See _FOR_UROMAN: the clean form does not use it.
        sounds = cut(romanize(word.translate(_FOR_UROMAN) if form == "rom_uroman" else word))
        applied = []
        for name, op in _OPS.items():
            changed = op(sounds)
            if changed != sounds and self._rng.random() < self.probabilities.get(name, 0.0):
                sounds = changed
                applied.append(name)
        if not applied:
            return clean(romanize(word)), []
        return "".join(s.text for s in sounds).lower(), applied

    def romanize(self, text: str, form: str) -> NoisyText:
        """Romanize Devanagari text with noise. noise_ops lists each operation used once."""
        used: dict[str, None] = {}

        def convert(match: re.Match[str]) -> str:
            roman, ops = self._word(match[0], form)
            used.update(dict.fromkeys(ops))
            return roman

        _, _, clean = _SCHEMES[form]
        noisy = _DEVANAGARI_WORD.sub(convert, text)
        # What is left in Devanagari is digits and dandas.
        romanize_rest = itrans_raw if form == "rom_itrans" else uroman_raw
        return NoisyText(romanize_rest(noisy).lower(), list(used))
