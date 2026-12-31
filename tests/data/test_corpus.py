import pytest

from lipisetu.data.passages import devanagari_share, sentences, split_passages
from lipisetu.data.topics import topic_of
from lipisetu.data.wikitext import article_paragraphs


def test_markup_is_removed_and_link_text_kept():
    wikitext = (
        "{{Infobox mountain|name=सगरमाथा}}\n"
        "'''सगरमाथा''' [[नेपाल]]को [[हिमाल|अग्लो हिमाल]] हो।<ref>{{cite web|title=x}}</ref>\n"
        '[[File:a.jpg|thumb|फोटो]]\n{| class="wikitable"\n| क || ख\n|}\n[[श्रेणी:हिमाल]]'
    )
    assert article_paragraphs(wikitext) == ["सगरमाथा नेपालको अग्लो हिमाल हो।"]


def test_reference_sections_are_dropped_but_later_sections_kept():
    wikitext = (
        "पहिलो वाक्य यहाँ छ।\n== सन्दर्भ सामग्रीहरू ==\nयो हटाइन्छ।\n=== उपशीर्षक ===\nयो पनि।\n"
        "== इतिहास ==\nयो रहन्छ।"
    )
    assert article_paragraphs(wikitext) == ["पहिलो वाक्य यहाँ छ।", "यो रहन्छ।"]


def test_inline_templates_keep_their_text():
    assert article_paragraphs("उचाइ {{convert|8848|m|ft}} छ, {{lang|en|Everest}} पनि भनिन्छ।") == [
        "उचाइ 8848 m छ, Everest पनि भनिन्छ।"
    ]


def test_leftover_markup_is_cleaned():
    assert article_paragraphs("यो </span>वाक्य ]]हो।") == ["यो वाक्य हो।"]


def test_sentences_end_at_danda_and_line_breaks():
    assert sentences("एक। दुई? तीन\nचार") == ["एक।", "दुई?", "तीन", "चार"]


@pytest.mark.parametrize("n_sentences", [1, 5, 19, 20, 21, 33, 57, 200])
def test_passages_keep_every_word_and_respect_the_limit(n_sentences):
    text = " ".join(f"यो वाक्य नम्बर {i} हो र यसमा दस शब्द छन्।" for i in range(n_sentences))
    passages = split_passages(text)
    assert " ".join(passages) == text
    sizes = [len(p.split()) for p in passages]
    assert max(sizes) <= 200
    if len(sizes) > 1:
        assert min(sizes) >= 80
    assert all(p.endswith("।") for p in passages)


def test_a_sentence_longer_than_a_passage_is_cut():
    text = "शब्द " * 450 + "।"
    assert max(len(p.split()) for p in split_passages(text)) <= 200
    assert split_passages("") == []


def test_devanagari_share():
    assert devanagari_share("नेपाल") == 1.0
    assert devanagari_share("Nepal") == 0.0
    assert devanagari_share("नेपाल abc") == 5 / 8
    assert devanagari_share("!") == 0.0


def test_topics():
    assert topic_of("क", ["नेपाली फुटबल खेलाडीहरू", "जीवित मानिसहरू"]) == "sports"
    assert topic_of("क", ["पर्वत जिल्लाका ठाउँहरू"]) == "geography"
    assert topic_of("कुनै कुरा", ["सन् १९८७ मा जन्म"]) == "other"


def test_measures_keep_both_ends_of_a_range():
    text = " ".join(
        article_paragraphs("यो चराको पखेटा {{convert|226|to|360|cm|in}} र {{convert|300|m|ft}} छ।")
    )
    assert "226 to 360 cm र 300 m" in text
