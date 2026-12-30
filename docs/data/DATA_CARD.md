# Data card

Every dataset the project uses, with source, date, licence and processing. Numbers come from the
statistics files the scripts write (`data/interim/extract_stats.json`,
`data/corpus/corpus_stats.json`).

## Passage corpus

| Item | Value |
|---|---|
| Source | Nepali Wikipedia, `newiki-20261201-pages-articles.xml.bz2` (dumps.wikimedia.org) |
| Dump date | 1 December 2026. **Frozen: never switch to another dump.** |
| SHA-1 | `3df9c383451ca0d277b377c7efef7c2509d63d4b` (matches the published checksum) |
| Downloaded | 30 December 2026 |
| Licence | CC BY-SA 4.0. Each passage keeps its article URL and revision id for attribution |
| Output | `data/corpus/passages.jsonl` (115 MB, not in git); 500-passage sample in `data/samples/` |
| SHA-256 of the output | `9ff83609c2d61d7dca4a6ab15c1211688520815f33f5cd0595e970670fc9f032` |

### Processing
1. `extract_wiki.py`: 77,637 pages in the dump. Dropped 34,924 pages outside the article
   namespace, 12,182 redirects, 142 disambiguation pages and 392 lists, leaving 29,997 articles.
2. `lipisetu/data/wikitext.py` removes tables, infoboxes, references, files, categories, image
   galleries, and the reference, "see also" and external-link sections. Headings are removed.
3. `build_passages.py` normalizes with `lipisetu.text.normalize`, drops 9,387 articles under
   50 words, and splits the rest on sentence boundaries.
4. Dropped 145 passages with less than 50% Devanagari letters, 21 under 30 words and 59 exact
   duplicates.

### Result
| | |
|---|---|
| Passages | 44,487 from 20,580 articles |
| Words | 5,834,965 |
| Words per passage | median 144, mean 131.2, minimum 30, maximum 200 |
| Passages of 100–200 words | 80.2%. The others are mostly short articles kept as one passage |

The corpus is under the 50,000-passage limit, so nothing was sampled out.

`pid` is `ne<page id>-<passage number>`.

### Topics
`passage_topics.tsv` gives each passage a broad topic from keyword rules on its Wikipedia
categories. It is used only to spread samples over subjects. The labels are rough and were not
checked by hand; 8,704 passages match no rule and are labelled `other`.

### Sample
`data/samples/passages.jsonl`: the first three passages of 20 well-known articles, then an even
draw over topics with a fixed seed. Articles in adult-film categories are left out of the sample.
They stay in the corpus.

### Known limits
- Many articles about villages and districts share almost the same sentences.
- Some articles are machine-translated or contain spelling mistakes. The text is kept as written.
- Lists and tables are missing, so facts that appear only in an infobox cannot be found.
