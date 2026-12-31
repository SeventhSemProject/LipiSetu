import pytest

pytest.importorskip("uroman")

from lipisetu.contracts import TrainPair
from lipisetu.data.noise import _OPS, CONFIG, NoiseGenerator
from lipisetu.data.romanize import itrans, uroman_form
from lipisetu.data.training import is_clean_context, is_clean_question, make_query

OFF = dict.fromkeys(_OPS, 0.0)


def noisy(word, form="rom_itrans", **ops):
    return NoiseGenerator({**OFF, **ops}).romanize(word, form)


def test_clean_forms_are_lowercase_ascii():
    for romanize in (itrans, uroman_form):
        text = romanize("सगरमाथा कति अग्लो छ?")
        assert text == text.lower() and text.isascii()


@pytest.mark.parametrize("form,clean", [("rom_itrans", itrans), ("rom_uroman", uroman_form)])
def test_without_noise_the_output_is_the_clean_form(form, clean):
    result = NoiseGenerator(OFF).romanize("नेपालको राजधानी कुन हो?", form)
    assert result.text == clean("नेपालको राजधानी कुन हो?")
    assert result.noise_ops == []


@pytest.mark.parametrize(
    "word,ops,expected",
    [
        ("नेपाल", {"drop_final_schwa": 1, "merge_vowel_length": 1}, "nepal"),
        ("सगरमाथा", {"drop_medial_schwa": 1, "merge_vowel_length": 1}, "sagarmatha"),
        ("छ", {"chh_to_x": 1}, "xa"),
        ("छ", {"chh_to_ch": 1}, "cha"),
        ("भयो", {"v_for_bh": 1}, "vayo"),
        ("फेरि", {"f_for_ph": 1}, "feri"),
        ("घर", {"remove_aspiration": 1, "drop_final_schwa": 1}, "gar"),
        ("देश", {"s_for_sh": 1, "drop_final_schwa": 1}, "des"),
        ("वन", {"w_for_v": 1, "drop_final_schwa": 1}, "wan"),
        ("विकास", {"b_for_v": 1, "merge_vowel_length": 1, "drop_final_schwa": 1}, "bikas"),
    ],
)
def test_each_rule_gives_a_known_spelling(word, ops, expected):
    result = noisy(word, **ops)
    assert result.text == expected
    assert set(result.noise_ops) == set(ops)


def test_spoken_final_schwa_stays():
    for word in ("म", "कृष्ण", "छैन"):
        assert noisy(word, drop_final_schwa=1).noise_ops == []


def test_ch_means_a_different_sound_in_each_scheme():
    assert noisy("च", "rom_uroman", chh_to_x=1).noise_ops == []
    assert noisy("छ", "rom_uroman", chh_to_x=1).text == "xa"


def test_same_seed_gives_the_same_text():
    text = "नेपालको सबैभन्दा ठूलो ताल कहाँ छ?"
    runs = [NoiseGenerator(dict.fromkeys(_OPS, 0.5), seed=7) for _ in range(2)]
    assert runs[0].romanize(text, "rom_itrans") == runs[1].romanize(text, "rom_itrans")


def test_real_variants_replace_the_word():
    generator = NoiseGenerator(OFF, real_variant=1, variants={"छ": (["xa"], [3])})
    result = generator.romanize("छ", "rom_itrans")
    assert (result.text, result.noise_ops) == ("xa", ["real_variant"])


def test_bad_settings_are_refused():
    with pytest.raises(ValueError, match="unknown"):
        NoiseGenerator({"typo": 0.1})
    with pytest.raises(ValueError, match="not a probability"):
        NoiseGenerator({"chh_to_x": 1.5})


def test_the_config_and_the_lexicon_load():
    assert set(NoiseGenerator.from_config(CONFIG).probabilities) == set(_OPS)


def test_training_filters():
    assert is_clean_question("नेपालको राजधानी कहाँ छ?")
    assert not is_clean_question("नेपालको राजधानी कहाँ छ")
    assert not is_clean_question("नेपालको столица कहाँ छ?")
    assert not is_clean_question("के के के के के के हो?")
    assert is_clean_context("नेपाल एक सुन्दर देश हो। " * 6)
    assert not is_clean_context("नेपाल एक देश हो।")


def test_make_query_fits_the_contract():
    noise = NoiseGenerator({**OFF, "chh_to_x": 1})
    for form in ("dev", "rom_itrans", "rom_uroman"):
        query, ops = make_query("यो के छ?", form, noise)
        TrainPair(query=query, pos_pid="p", form=form, noise_ops=ops, origin="test")
        assert bool(ops) == (form != "dev")
