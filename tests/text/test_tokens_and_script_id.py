import pytest

from lipisetu.contracts import DetectedScript
from lipisetu.text.function_words import function_words
from lipisetu.text.script_id import Tag, detect_script, nepali_probability, tag_text
from lipisetu.text.tokens import tokenize, words


def test_devanagari_words_stay_whole():
    assert tokenize("काठमाडौँको जनसंख्या कति छ?") == ["काठमाडौँको", "जनसंख्या", "कति", "छ", "?"]


def test_tokens_split_by_script_and_punctuation():
    assert tokenize("COVID-19को 1,234 don't।") == ["COVID", "-", "19", "को", "1,234", "don't", "।"]
    assert words("(नेपाल, 2072)") == ["नेपाल", "2072"]
    assert tokenize("") == []


@pytest.mark.parametrize(
    ("query", "script"),
    [
        ("सगरमाथा कति अग्लो छ?", DetectedScript.DEVANAGARI),
        ("sagarmatha kati aglo cha", DetectedScript.ROMANIZED),
        ("Mount Everest kati height cha?", DetectedScript.MIXED),
        ("नेपालको population कति छ", DetectedScript.MIXED),
        ("what is the capital city", DetectedScript.ENGLISH),
        ("2072 ?", DetectedScript.UNKNOWN),
        ("", DetectedScript.UNKNOWN),
    ],
)
def test_detect_script(query, script):
    assert detect_script(tag_text(query)) is script


def test_tags():
    tags = [token.tag for token in tag_text("Mount Everest kati छ 2072 ?")]
    assert tags == [Tag.ENGLISH, Tag.ENGLISH, Tag.ROMANIZED, Tag.DEVANAGARI, Tag.NUMBER, Tag.OTHER]


def test_function_words_are_nepali_in_every_common_spelling():
    readings = function_words()
    assert readings["cha"] == readings["chha"] == readings["xa"] == ("छ",)
    assert readings["ma"] == ("मा", "म")
    assert all(nepali_probability(word) > 0.5 for word in readings)
