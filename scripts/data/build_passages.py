"""Build data/corpus/passages.jsonl from the extracted articles.

Normalizes with lipisetu.text.normalize, drops stubs, splits on sentence boundaries, drops
passages that are mostly not Devanagari, and removes exact duplicates. Also writes
passage_topics.tsv (pid, topic, adult flag), used only for sampling.
"""

import argparse
import json
import statistics
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
from urllib.parse import quote

from lipisetu.contracts import Passage
from lipisetu.data.passages import devanagari_share, split_passages
from lipisetu.data.topics import ADULT, topic_of
from lipisetu.text.normalize import normalize

ARTICLES = Path("data/interim/articles.jsonl")
OUT = Path("data/corpus/passages.jsonl")
MIN_ARTICLE_WORDS = 50
MIN_PASSAGE_WORDS = 30
MIN_DEVANAGARI = 0.5


def convert(line: str) -> tuple[Counter, list[tuple[Passage, str, bool]]]:
    article = json.loads(line)
    dropped: Counter[str] = Counter()
    text = normalize("\n".join(article["paragraphs"]))
    if len(text.split()) < MIN_ARTICLE_WORDS:
        return Counter(stub_articles=1), []
    title = normalize(article["title"])
    topic = topic_of(title, article["categories"])
    adult = bool(ADULT.search(" ".join([title, *article["categories"]])))
    url = "https://ne.wikipedia.org/wiki/" + quote(article["title"].replace(" ", "_"))
    rows = []
    for i, body in enumerate(split_passages(text)):
        n_words = len(body.split())
        if n_words < MIN_PASSAGE_WORDS:
            dropped["short_passages"] += 1
        elif devanagari_share(body) < MIN_DEVANAGARI:
            dropped["non_devanagari_passages"] += 1
        else:
            passage = Passage(
                pid=f"ne{article['page_id']}-{i}",
                title=title,
                text=body,
                url=url,
                wiki_revid=article["revid"],
                n_words=n_words,
            )
            rows.append((passage, topic, adult))
    return dropped, rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--articles", type=Path, default=ARTICLES)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    stats: Counter[str] = Counter()
    topics: Counter[str] = Counter()
    lengths: list[int] = []
    articles: set[str] = set()
    seen: set[str] = set()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    topic_path = args.out.with_name("passage_topics.tsv")
    with (
        Pool(args.workers) as pool,
        args.articles.open(encoding="utf-8") as lines,
        args.out.open("w", encoding="utf-8") as out,
        topic_path.open("w", encoding="utf-8") as topic_out,
    ):
        for dropped, rows in pool.imap(convert, lines, chunksize=100):
            stats.update(dropped)
            for passage, topic, adult in rows:
                if passage.text in seen:
                    stats["duplicate_passages"] += 1
                    continue
                seen.add(passage.text)
                out.write(passage.model_dump_json() + "\n")
                topic_out.write(f"{passage.pid}\t{topic}\t{int(adult)}\n")
                lengths.append(passage.n_words)
                topics[topic] += 1
                articles.add(passage.url)

    report = {
        "passages": len(lengths),
        "articles": len(articles),
        "words": sum(lengths),
        "words_per_passage": {
            "min": min(lengths),
            "median": statistics.median(lengths),
            "mean": round(statistics.mean(lengths), 1),
            "max": max(lengths),
            "share_100_to_200": round(sum(100 <= n <= 200 for n in lengths) / len(lengths), 3),
        },
        "dropped": dict(stats),
        "topics": dict(topics.most_common()),
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    args.out.with_name("corpus_stats.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
