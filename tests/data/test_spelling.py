import pytest

from lipisetu.data.spelling import (
    is_romanized_nepali,
    respellings,
    roman_words,
    same_sounds,
)
from lipisetu.data.spelling_rates import rates, spelled


def test_words_with_repeated_letters():
    assert roman_words("Ramrooo xa!! राम्रो 100") == ["ramro", "xa"]


def test_nepali_comments_are_kept_and_hindi_ones_are_not():
    assert is_romanized_nepali(roman_words("yo geet dherai ramro xa"))
    assert not is_romanized_nepali(roman_words("ye gana bahut accha hai"))
    assert not is_romanized_nepali(roman_words("this song is very nice"))


@pytest.mark.parametrize(
    "roman,native",
    [
        ("vayo", "भयो"), ("bhayo", "भयो"), ("hunxa", "हुन्छ"), ("huncha", "हुन्छ"),
        ("raamro", "राम्रो"), ("nepal", "नेपाल"), ("bikas", "विकास"), ("kaha", "कहाँ"),
        ("khayo", "खायो"),
    ],
)  # fmt: skip
def test_spellings_of_the_same_word(roman, native):
    assert same_sounds(roman, native)


@pytest.mark.parametrize(
    "roman,native", [("ramro", "राम्रा"), ("sune", "सुन"), ("paro", "प्रो"), ("yama", "आमा")]
)
def test_spellings_of_another_word(roman, native):
    assert not same_sounds(roman, native)


def test_respellings():
    assert respellings("xa") == ["chha"]
    assert respellings("vayo") == ["vayo", "bhayo"]


def test_choices_in_a_spelling():
    assert spelled("भयो", "vayo") == [("भ", "v"), ("spoken schwa", "a")]
    assert dict(spelled("नेपाल", "nepal")) == {"आ": "a", "silent schwa at the end": ""}
    assert spelled("नेपाल", "bharat") is None


def test_rates_over_typed_words_and_over_different_words():
    result = rates([("छ", "xa", 9), ("छ", "chha", 1), ("छोरी", "chori", 10)])
    sound = result["features"]["छ"]
    assert sound["share_of_typed"] == {"chh": 0.05, "ch": 0.5, "x": 0.45}
    assert sound["mean_over_words"] == {"chh": 0.05, "ch": 0.5, "x": 0.45}
    assert result["lined_up"] == 1
