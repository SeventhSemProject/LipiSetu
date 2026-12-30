"""Extract article text from the frozen Nepali Wikipedia dump.

Writes one JSON line per article: page id, revision id, title, categories, paragraphs.
The text is not normalized here; build_passages.py does that.
"""

import argparse
import bz2
import json
import re
from collections import Counter
from collections.abc import Iterator
from multiprocessing import Pool
from pathlib import Path
from xml.etree import ElementTree

from lipisetu.data.wikitext import article_paragraphs

DUMP = Path("data/raw/newiki/newiki-20261201-pages-articles.xml.bz2")
OUT = Path("data/interim/articles.jsonl")

DISAMBIGUATION = re.compile(
    r"\{\{\s*(disambig[a-z]*|dab|hndis|geodis|surname|अस्पष्टता|स्पष्टता|बहुविकल्पी)[\s\u200e\u200d]*[|}]",
    re.IGNORECASE,
)
LIST_TITLE = re.compile(r"(सूची|सुची|नामावली|\blist of\b)", re.IGNORECASE)
CATEGORY = re.compile(r"\[\[\s*(?:श्रेणी|category)\s*:\s*([^\]|]+)", re.IGNORECASE)


def pages(dump: Path) -> Iterator[dict]:
    with bz2.open(dump, "rb") as stream:
        root = None
        for event, elem in ElementTree.iterparse(stream, events=("start", "end")):
            if root is None:
                root = elem
            if event != "end" or not elem.tag.endswith("}page"):
                continue
            ns = elem.tag[: elem.tag.index("}") + 1]
            revision = elem.find(f"{ns}revision")
            yield {
                "ns": int(elem.findtext(f"{ns}ns")),
                "page_id": int(elem.findtext(f"{ns}id")),
                "revid": int(revision.findtext(f"{ns}id")),
                "title": elem.findtext(f"{ns}title"),
                "redirect": elem.find(f"{ns}redirect") is not None,
                "text": revision.findtext(f"{ns}text") or "",
            }
            root.clear()


def process(page: dict) -> tuple[str, dict | None]:
    if page["ns"] != 0:
        return "other_namespace", None
    if page["redirect"]:
        return "redirect", None
    if DISAMBIGUATION.search(page["text"]) or "(अस्पष्टता)" in page["title"]:
        return "disambiguation", None
    if LIST_TITLE.search(page["title"]):
        return "list", None
    return "article", {
        "page_id": page["page_id"],
        "revid": page["revid"],
        "title": page["title"],
        "categories": [c.strip() for c in CATEGORY.findall(page["text"])],
        "paragraphs": article_paragraphs(page["text"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dump", type=Path, default=DUMP)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    counts: Counter[str] = Counter()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with Pool(args.workers) as pool, args.out.open("w", encoding="utf-8") as out:
        for kind, article in pool.imap(process, pages(args.dump), chunksize=50):
            counts[kind] += 1
            if article:
                out.write(json.dumps(article, ensure_ascii=False) + "\n")
    stats = {"dump": args.dump.name, "pages": counts.total(), **dict(sorted(counts.items()))}
    args.out.with_name("extract_stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
