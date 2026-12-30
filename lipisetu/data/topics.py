"""Assign each article one broad topic from its Wikipedia categories.

Keyword rules, checked in order. They are only used to spread samples over subjects, so a few
wrong labels do no harm. Articles that match nothing get the topic "other".
"""

import re
from collections.abc import Iterable

# Maintenance categories say nothing about the subject.
_MAINTENANCE = re.compile(
    r"(मा बनाइएका|सुधारिएका|सुधार गरिएका|अनुवाद|पुनरावलोकन|जीवित मानिस|मा जन्म|मा मृत्यु|"
    r"articles|pages|विकि|cs1|ठुटो)",
    re.IGNORECASE,
)

ADULT = re.compile(r"(अश्लील|एभिएन पुरस्कार|एक्सबिज|कामुक|यौन|पोर्न|porn)", re.IGNORECASE)

_RULES: tuple[tuple[str, str], ...] = (
    ("sports", r"फुटबल|क्रिकेट|खेल|ओलम्पिक|कुस्ती|टेनिस|भलिबल|ला लिगा|फिफा|च्याम्पियन"),
    (
        "film_music",
        r"चलचित्र|अभिने|गायक|गायिका|सङ्गीत|संगीत|गीत|फिल्म|टेलिभिजन|बाजा|एल्बम|नृत्य|मोडल|रङ्गकर्मी",
    ),
    (
        "health",
        r"रोग|औषध|औषधि|स्वास्थ्य|चिकित्सा|अस्पताल|जडीबुटी|आयुर्वेद|भाइरस|शरीर|मानसिक",
    ),
    (
        "nature",
        r"वनस्पति|चरा|जनावर|फूल|रूख|रुख|पोथ्रा|फलफूल|कीरा|माछा|स्तनधारी|सरीसृप|जीवजन्तु|"
        r"वन्यजन्तु|राष्ट्रिय निकुञ्ज|आरक्ष|प्रजाति",
    ),
    (
        "science",
        r"विज्ञान|भौतिक|रसायन|रासायनिक|गणित|खगोल|वैज्ञानिक|ग्रह|तत्त्व|तत्व|अन्तरिक्ष|ज्यामिति",
    ),
    (
        "technology",
        r"प्रविधि|कम्प्युटर|कम्प्यूटर|सफ्टवेयर|इन्टरनेट|दूरसञ्चार|टेलिकम|मोबाइल|वेबसाइट|गुगल|"
        r"प्रोग्रामिङ|इलेक्ट्रोनिक|इन्जिनियरिङ|अभियान्त्रिकी",
    ),
    (
        "religion_culture",
        r"चाडपर्व|पर्व(?!त)|हिन्दु देव|देवी|देवता|मन्दिर|धर्म|धार्मिक|पुराण|वेद|महाभारत|रामायण|बौद्ध|"
        r"संस्कृति|परम्परा|ऋषि|(?<!प्र)जाति|थरहरू|इस्लाम|क्रिस्चियन|उपनिषद|विष्णु|गोत्र|भागवत",
    ),
    ("language_literature", r"भाषा|साहित्य|उपन्यास|कवि|लेखक|लिपि|व्याकरण|कथा|पुस्तक|मदन पुरस्कार"),
    (
        "history",
        r"इतिहास|राजाहरू|वंश|युद्ध|साम्राज्य|एकीकरण|प्राचीन|शताब्दी|सम्राट|राणा|विद्रोह|सभ्यता",
    ),
    (
        "politics",
        r"राजनीति|सरकार|मन्त्री|सांसद|संविधान|निर्वाचन|राजनीतिक दल|पार्टी|सभासद|राष्ट्रपति|मन्त्रालय|"
        r"कानुन|कानून|संसद|न्याय|सैन्य",
    ),
    (
        "economy",
        r"अर्थ|बैंक|बैङ्क|कम्पनी|उद्योग|व्यापार|वाणिज्य|लेखा|मुद्रा|जलविद्युत|कृषि|वायुसेवा|यातायात|"
        r"राजमार्ग|विमानस्थल",
    ),
    ("education", r"शिक्षा|विश्वविद्यालय|विद्यालय|कलेज|क्याम्पस|अनुसन्धान"),
    ("food", r"खाना|खाद्य|परिकार|भोजन|तरकारी|पेय|मिठाई"),
    (
        "geography",
        r"ठाउँ|जिल्ला|नगरपालिका|गाउँपालिका|भूगोल|नदी|ताल|हिमाल|पहाड|देश|सहर|शहर|राजधानी|प्रदेश|"
        r"राज्य|महादेश|पर्यट|प्रान्त|द्वीप|उपजिल्ला|मरुभूमि|महासागर|हिमनदी|युरोप|एसिया|अफ्रिका",
    ),
)  # fmt: skip
_COMPILED = tuple((topic, re.compile(pattern)) for topic, pattern in _RULES)
TOPICS = tuple(topic for topic, _ in _RULES) + ("other",)


def topic_of(title: str, categories: Iterable[str]) -> str:
    """The topic most categories agree on. Rule order breaks ties; the title is a fallback."""
    votes = dict.fromkeys(TOPICS, 0)
    for category in categories:
        if _MAINTENANCE.search(category):
            continue
        for topic, pattern in _COMPILED:
            if pattern.search(category):
                votes[topic] += 1
                break
    best = max(TOPICS, key=lambda t: votes[t])
    if votes[best]:
        return best
    return next((topic for topic, pattern in _COMPILED if pattern.search(title)), "other")
