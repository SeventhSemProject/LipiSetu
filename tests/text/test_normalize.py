import random
import unicodedata

import pytest

from lipisetu.text import fold, fold_with_log, normalize, normalize_with_log


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("\u0958\u0932\u092e", "\u0915\u093c\u0932\u092e"),  # composed nukta letter -> NFC
        ("नेपा\u200bल", "नेपाल"),
        ("\ufeffनेपाल", "नेपाल"),
        ("अाज", "आज"),
        ("अाेखर", "ओखर"),
        ("नेपालकाे", "नेपालको"),
        ("काठमाडाैँ", "काठमाडौँ"),
        ("एेन", "ऐन"),
        ("संंघ", "संघ"),
        ("दु:ख", "दुःख"),
        ("नाम: राम", "नाम: राम"),
        ("समय १०:३०", "समय १०:३०"),
        ("यो हो|", "यो हो।"),
        ("यो हो | त्यो", "यो हो । त्यो"),
        ("a | b", "a | b"),
        ("समाप्त॥", "समाप्त।"),
        ("  धेरै \t  खाली  ", "धेरै खाली"),
        ("पहिलो \n\n दोस्रो", "पहिलो\nदोस्रो"),
        ("", ""),
    ],
)
def test_normalize(raw, clean):
    assert normalize(raw) == clean


def test_joiner_that_shapes_a_letter_is_kept():
    word = "गर्\u200dयो"
    assert normalize(word) == word
    assert normalize("ग\u0931्यो") == word
    assert normalize("श्रीमान्\u200cको") == "श्रीमान्\u200cको"


def test_stray_joiners_are_removed():
    assert normalize("नेपा\u200dल") == "नेपाल"
    assert normalize("छन्\u200d ।") == "छन् ।"


def test_normalize_keeps_correct_spelling():
    for word in ["काठमाडौँ", "दुःख", "ज्ञान", "क्षेत्र", "ऋषि", "२०७२", "सङ्घ", "छन्", "फ़"]:
        assert normalize(word) == unicodedata.normalize("NFC", word)


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("गर्\u200dयो", "गर्यो"),
        ("फ़ारसी", "फारसी"),
        ("काठमाडौँ", "काठमाडौं"),
        ("सङ्घ", "संघ"),
        ("हिन्दी", "हिंदी"),
        ("सम्बन्ध", "संबंध"),
        ("दुःख", "दुख"),
        ("छन्", "छन"),
        ("२०७२", "2072"),
        ("Everest", "everest"),
    ],
)
def test_fold_merges_variants(a, b):
    assert fold(a) == fold(b)


@pytest.mark.parametrize(
    ("a", "b"), [("दिन", "दीन"), ("काम", "खाम"), ("ताल", "टाल"), ("सन्मान", "समान"), ("अन्य", "अंय")]
)
def test_fold_keeps_different_words_apart(a, b):
    assert fold(a) != fold(b)


def test_fold_rule_can_be_skipped():
    assert fold("२०७२", skip={"digits"}) == "२०७२"
    with pytest.raises(ValueError, match="unknown fold rules"):
        fold("x", skip={"digit"})


def test_logs_name_the_rules():
    assert normalize_with_log("नेपालकाे अाज") == ("नेपालको आज", [("split_vowel", 2)])
    assert normalize_with_log("नेपाल") == ("नेपाल", [])
    assert [c.rule for c in fold_with_log("काठमाडौँ २")[1]] == ["chandrabindu", "digits"]


def test_running_twice_changes_nothing():
    alphabet = "कनरणङमपघयअआएाेैौोि्ंँः़ऱऩ०५ abZ|:॥।\n\u200b\u200c\u200d\u00ad\u0958\u0901"
    rng = random.Random(0)
    for _ in range(20_000):
        text = "".join(rng.choices(alphabet, k=rng.randint(1, 12)))
        once = normalize(text)
        assert normalize(once) == once, repr(text)
        folded = fold(text)
        assert fold(folded) == folded, repr(text)
        assert fold(once) == folded, repr(text)
