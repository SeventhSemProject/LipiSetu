"""Compare how people spell with how the synthetic romanizers spell.

Reads the lexicon, writes data/lexicon/spelling_stats.json and prints Markdown tables for
docs/data/spelling_variation.md.
"""

import json
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from lipisetu.data.noise import CONFIG, NoiseGenerator
from lipisetu.data.romanize import ROMANIZERS
from lipisetu.data.spelling_rates import CHOICES, rates

LEXICON = Path("data/lexicon/roman_variants.tsv")
OUT = Path("data/lexicon/spelling_stats.json")
DRAWS = 20  # noisy spellings generated per word and form


def observed() -> dict[str, Counter[str]]:
    """Devanagari word -> how often each spelling was typed in the comments."""
    words: dict[str, Counter[str]] = defaultdict(Counter)
    for line in LEXICON.read_text(encoding="utf-8").splitlines()[1:]:
        native, roman, _, comments, _ = line.split("\t")
        if int(comments):
            words[native][roman] += int(comments)
    return words


def coverage(people: dict[str, Counter[str]], made: dict[str, Counter[str]]) -> dict[str, float]:
    """How much of what people typed is among the spellings that were made."""
    typed = sum(c.total() for c in people.values())
    hit = sum(n for w, c in people.items() for r, n in c.items() if r in made[w])
    word_mean = sum(
        sum(n for r, n in c.items() if r in made[w]) / c.total() for w, c in people.items()
    ) / len(people)
    top = sum(c.most_common(1)[0][0] in made[w] for w, c in people.items()) / len(people)
    return {
        "typed_words": round(hit / typed, 3),
        "mean_over_words": round(word_mean, 3),
        "most_common_spelling": round(top, 3),
    }


def main() -> None:
    people = observed()
    settings = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    made: dict[str, dict[str, Counter[str]]] = {}
    for form, romanize in ROMANIZERS.items():
        made[f"{form}, clean"] = {w: Counter([romanize(w)]) for w in people}
        # Rules only: replacing words from the lexicon would copy the answers.
        noise = NoiseGenerator(settings["ops"], seed=settings["seed"])
        made[f"{form}, noise"] = {
            w: Counter(noise.romanize(w, form).text for _ in range(DRAWS)) for w in people
        }

    def feature_rates(words: dict[str, Counter[str]]) -> dict:
        return rates((w, r, n) for w, c in words.items() for r, n in c.items())

    spellings = sorted((len(c) for c in people.values()), reverse=True)
    stats = {
        "words": len(people),
        "typed_words": sum(c.total() for c in people.values()),
        "words_with_several_spellings": sum(n > 1 for n in spellings),
        "most_spellings_for_a_word": spellings[0],
        "people": feature_rates(people),
        "synthetic": {name: feature_rates(words) for name, words in made.items()},
        "coverage": {name: coverage(people, words) for name, words in made.items()},
    }
    OUT.write_text(json.dumps(stats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    names = list(made)
    print("| Sound | Spelling | People: typed words | People: average over words |", end=" ")
    print(" | ".join(names), "|")
    print("|---" * (4 + len(names)) + "|")
    for feature, options in CHOICES.items():
        ours = stats["people"]["features"][feature]
        for option in options:
            cells = [ours["share_of_typed"][option], ours["mean_over_words"][option]]
            for name in names:
                theirs = stats["synthetic"][name]["features"].get(feature)
                cells.append(theirs["mean_over_words"][option] if theirs else None)
            shown = " | ".join("-" if c is None else f"{c:.1%}" for c in cells)
            print(f"| {feature} | {option or '(nothing)'} | {shown} |")
    print("\n| Spellings made | Of all typed words | Average over words | Top spelling found |")
    print("|---|---|---|---|")
    for name, c in stats["coverage"].items():
        print(f"| {name} | " + " | ".join(f"{v:.1%}" for v in c.values()) + " |")
    print({k: v for k, v in stats.items() if isinstance(v, int)}, stats["people"]["lined_up"])
    print({n: s["lined_up"] for n, s in stats["synthetic"].items()})


if __name__ == "__main__":
    main()
