"""Write the committed 500-passage sample, spread over topics.

The first passages of a few well-known articles are always included, so a demo on the sample can
answer common questions. The rest is drawn evenly from every topic with a fixed seed.
"""

import argparse
import random
from collections import defaultdict
from pathlib import Path

from lipisetu.contracts import Passage

CORPUS = Path("data/corpus/passages.jsonl")
OUT = Path("data/samples/passages.jsonl")
SEED = 20261201
CORE_PASSAGES = 3
CORE_TITLES = (
    "नेपाल", "सगरमाथा", "काठमाडौँ", "गौतम बुद्ध", "लुम्बिनी", "पृथ्वीनारायण शाह", "पोखरा महानगरपालिका",
    "भानुभक्त आचार्य", "लक्ष्मीप्रसाद देवकोटा", "दसैँ", "तिहार", "पशुपतिनाथ मन्दिर", "अन्नपूर्ण",
    "सप्तकोशी नदी", "नेपाली भाषा", "चितवन राष्ट्रिय निकुञ्ज", "राराताल", "मुटु", "चन्द्रमा", "क्रिकेट",
)  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--size", type=int, default=500)
    args = parser.parse_args()

    topics, adult = {}, set()
    for line in args.corpus.with_name("passage_topics.tsv").open(encoding="utf-8"):
        pid, topic, flag = line.rstrip("\n").split("\t")
        topics[pid] = topic
        if flag == "1":
            adult.add(pid)

    with args.corpus.open(encoding="utf-8") as lines:
        passages = [Passage.model_validate_json(line) for line in lines]
    chosen: dict[str, Passage] = {}
    pools: dict[str, list[Passage]] = defaultdict(list)
    found = set()
    for p in passages:
        if p.title in CORE_TITLES and int(p.pid.rsplit("-", 1)[1]) < CORE_PASSAGES:
            chosen[p.pid] = p
            found.add(p.title)
        elif p.pid not in adult:
            pools[topics[p.pid]].append(p)
    print("core titles not in the corpus:", sorted(set(CORE_TITLES) - found) or "none")

    rng = random.Random(SEED)
    for topic in sorted(pools):
        rng.shuffle(pools[topic])
    while len(chosen) < args.size:
        for topic in sorted(pools):
            if len(chosen) < args.size:
                p = pools[topic].pop()
                chosen[p.pid] = p

    args.out.parent.mkdir(parents=True, exist_ok=True)
    order = [p for p in passages if p.pid in chosen]
    args.out.write_text("".join(p.model_dump_json() + "\n" for p in order), encoding="utf-8")
    print(f"{len(order)} passages from {len({p.url for p in order})} articles -> {args.out}")


if __name__ == "__main__":
    main()
