"""Train the Romanized Nepali vs English word classifier.

Data: Aksharantar Nepali romanizations (Nepali) and wordfreq's most common English words.
Writes lipisetu/text/script_id_weights.json and results/components/script_id.json.

uv run --extra train python scripts/text/train_script_id.py AKSHARANTAR_FOLDER
The folder holds nep_train.json, nep_valid.json and nep_test.json from nep.zip:
https://huggingface.co/datasets/ai4bharat/Aksharantar
"""

import argparse
import json
import random
import re
from pathlib import Path

from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from wordfreq import top_n_list, zipf_frequency

from lipisetu.text.function_words import function_words
from lipisetu.text.script_id import WEIGHTS_PATH, features, nepali_probability

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "results/components/script_id.json"
WORD = re.compile(r"^[a-z]+$")
SEED = 13
N_MINED = 20_000
N_ENGLISH = 20_000
MAX_FEATURES = 12_000


def romanizations(path: Path) -> tuple[set[str], set[str]]:
    """Words romanized by people, and words mined automatically from text."""
    human, mined = set(), set()
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            word = row["english word"].lower()
            if WORD.match(word) and row["source"] in ("AK-Freq", "AK-Uni", "IndicCorp"):
                (mined if row["source"] == "IndicCorp" else human).add(word)
    return human, mined


def accuracy(words: list[str], nepali: bool) -> float:
    return sum((nepali_probability(w) >= 0.5) == nepali for w in words) / len(words)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aksharantar", type=Path)
    folder = parser.parse_args().aksharantar
    rng = random.Random(SEED)

    # Named entities are left out: a name such as "london" belongs to both languages.
    test_nepali, _ = romanizations(folder / "nep_test.json")
    human, mined = romanizations(folder / "nep_train.json")
    human |= romanizations(folder / "nep_valid.json")[0]
    nepali = human | set(rng.sample(sorted(mined), N_MINED))

    english = [w for w in top_n_list("en", N_ENGLISH) if WORD.match(w)]
    english = [w for w in english if (len(w) > 1 or w in "ai") and w not in function_words()]
    # A word in both lists is English only if it is common there ("the", but not "kati").
    common = {w for w in english if zipf_frequency(w, "en") >= 5.0}
    english = [w for w in english if w in common or w not in nepali | test_nepali]
    nepali -= common
    test_nepali -= common | set(function_words())
    nepali -= test_nepali

    # Every tenth English word is held out, so the test covers common and rare words.
    test_english = english[::10]
    train_english = [w for i, w in enumerate(english) if i % 10]
    train_nepali = sorted(nepali)

    texts = train_nepali + train_english
    labels = [1] * len(train_nepali) + [0] * len(train_english)
    # Words that people type often count for more.
    weights = [3.0 if w in human else 1.0 for w in train_nepali]
    weights += [max(1.0, zipf_frequency(w, "en") - 2) for w in train_english]

    vectorizer = CountVectorizer(analyzer=features, binary=True, max_features=MAX_FEATURES)
    matrix = vectorizer.fit_transform(texts)
    model = LogisticRegression(C=1.0, tol=1e-3, max_iter=300, class_weight="balanced")
    model.fit(matrix, labels, sample_weight=weights)

    names = vectorizer.get_feature_names_out()
    learned = {n: round(float(c), 3) for n, c in zip(names, model.coef_[0], strict=True)}
    payload = {
        "bias": round(float(model.intercept_[0]), 3),
        "weights": {n: c for n, c in sorted(learned.items()) if c},
    }
    WEIGHTS_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    nepali_probability.cache_clear()

    held_out_nepali = sorted(test_nepali)
    common_test = [w for w in test_english if zipf_frequency(w, "en") >= 4.0]
    result = {
        "train_words": {"nepali": len(train_nepali), "english": len(train_english)},
        "test_words": {"nepali": len(held_out_nepali), "english": len(test_english)},
        "accuracy_nepali": round(accuracy(held_out_nepali, True), 4),
        "accuracy_english": round(accuracy(test_english, False), 4),
        "accuracy_english_common_words": round(accuracy(common_test, False), 4),
        "note": "Single words, no context. Test words are not in the training data, and words "
        "from function_words.tsv are not counted.",
    }
    result["balanced_accuracy"] = round(
        (result["accuracy_nepali"] + result["accuracy_english"]) / 2, 4
    )
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
