import pytest

from lipisetu.text.romanize_display import to_roman

COMMON_WORDS = {
    "नेपाल": "nepal",
    "छ": "chha",
    "काठमाडौं": "kathmandau",
    "काठमाडौँको": "kathmandauko",
    "सगरमाथा": "sagarmatha",
    "राजधानी": "rajdhani",
    "हिमाल": "himal",
    "पहाड": "pahad",
    "सरकार": "sarkar",
    "जनकपुर": "janakpur",
    "नगरपालिका": "nagarpalika",
    "घरमा": "gharma",
    "उसको": "usko",
    "घटना": "ghatana",
    "धर्म": "dharma",
    "शब्द": "shabda",
    "अन्त": "anta",
    "क्षेत्र": "kshetra",
    "राष्ट्रपति": "rashtrapati",
    "विश्व": "vishwa",
    "ज्ञान": "gyan",
    "ऋषि": "rishi",
    "दुःख": "dukha",
    "जङ्गल": "jangal",
    "पञ्चायत": "panchayat",
    "संसार": "sansar",
    "सम्बन्ध": "sambandha",
    "संविधान": "sanvidhan",
    "गाउँ": "gaun",
    "फूल": "phul",
    "ठूलो": "thulo",
    "हुन्छ": "hunchha",
    "छन्": "chhan",
    "गर्\u200dयो": "garyo",
    "भएको": "bhaeko",
    "र": "ra",
    "कोर्ट": "kort",
    "स्पष्ट": "spashta",
    "गर्दछ": "gardachha",
    "राष्ट्रिय": "rashtriya",
    "पूर्व": "purva",
    "तर": "tara",
    "पानी": "pani",
}


@pytest.mark.parametrize(("native", "roman"), COMMON_WORDS.items())
def test_common_words(native, roman):
    assert to_roman(native) == roman


def test_sentence_keeps_punctuation_and_citations():
    text = "सगरमाथाको उचाइ ८,८४८.८६ मिटर छ । [1] (Mount Everest)"
    assert to_roman(text) == "sagarmathako uchai 8,848.86 mitar chha. [1] (Mount Everest)"


def test_long_vowels_option():
    assert to_roman("नेपाल", long_vowels=True) == "nepaal"


def test_no_devanagari_or_itrans_symbols_are_left():
    text = "ऑफिस ज़मीन श्रीमान् ॐ अङ्क लृ वाङ्मय चाँद विज्ञान।"
    assert to_roman(text).isascii()
    assert not set(to_roman(text)) & set("~^{}|")
    assert to_roman("") == ""
