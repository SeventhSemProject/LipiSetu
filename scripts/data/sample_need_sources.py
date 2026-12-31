"""Pick source passages for drafting information needs, spread evenly over topics.

One passage per article, from its first two passages, at least 80 words long. Adult-film
articles, the topic "other" and near-identical village articles are left out.
Prints pid, topic, title and the start of each passage for the person or agent drafting.
"""

import argparse
import random
from collections import defaultdict
from pathlib import Path

from lipisetu.contracts import Passage
from lipisetu.data.topics import TOPICS

CORPUS = Path("data/corpus/passages.jsonl")
SEED = 20270104


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-topic", type=int, default=16)
    parser.add_argument("--words", type=int, default=60, help="words of each passage to print")
    args = parser.parse_args()

    labels = {}
    for line in CORPUS.with_name("passage_topics.tsv").open(encoding="utf-8"):
        pid, topic, adult = line.rstrip("\n").split("\t")
        labels[pid] = topic if adult == "0" else None
    by_topic: dict[str, dict[str, list[Passage]]] = defaultdict(lambda: defaultdict(list))
    with CORPUS.open(encoding="utf-8") as lines:
        for line in lines:
            p = Passage.model_validate_json(line)
            topic = labels[p.pid]
            if topic in (None, "other") or p.n_words < 80 or "पूर्व प्रशासनिक विभाजन" in p.text:
                continue
            if int(p.pid.rsplit("-", 1)[1]) < 2:
                by_topic[topic][p.url].append(p)

    rng = random.Random(SEED)
    for topic in TOPICS:
        articles = by_topic.get(topic, {})
        for url in rng.sample(sorted(articles), min(args.per_topic, len(articles))):
            p = rng.choice(articles[url])
            print(f"{p.pid}\t{topic}\t{p.title}\t{' '.join(p.text.split()[: args.words])}")


if __name__ == "__main__":
    main()
