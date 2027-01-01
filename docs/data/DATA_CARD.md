# Data card

Every dataset the project uses, with source, date, licence and processing. Numbers come from the
statistics files the scripts write (`data/interim/extract_stats.json`,
`data/corpus/corpus_stats.json`, `data/interim/lexicon_stats.json`,
`data/train/train_stats.json`).

## Passage corpus

| Item | Value |
|---|---|
| Source | Nepali Wikipedia, `newiki-20261201-pages-articles.xml.bz2` (dumps.wikimedia.org) |
| Dump date | 1 December 2026. **Frozen: never switch to another dump.** |
| SHA-1 | `3df9c383451ca0d277b377c7efef7c2509d63d4b` (matches the published checksum) |
| Downloaded | 30 December 2026 |
| Licence | CC BY-SA 4.0. Each passage keeps its article URL and revision id for attribution |
| Output | `data/corpus/passages.jsonl` (115 MB, not in git); 500-passage sample in `data/samples/` |
| SHA-256 of the output | `da2d6162df6c51f6d737ff0be3059762e78f7966ffc2aa7c97bebb907319b6d2` |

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
| Passages | 44,490 from 20,580 articles |
| Words | 5,835,199 |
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

## Public datasets

Downloaded on 30 December 2026 by `scripts/data/download_public.sh`, which checks each SHA-256.
None of the raw files are in git.

| Dataset | Used for | Size | Licence |
|---|---|---|---|
| [Aksharantar](https://huggingface.co/datasets/ai4bharat/Aksharantar), Nepali | Lexicon, check of the word matcher | 2,397,414 train, 2,804 valid, 4,101 test pairs | CC-BY (manual part), CC0 (mined and existing sources) |
| [Nepali-Flow-Roman](https://huggingface.co/datasets/Boredoom17/Nepali-Flow-Roman) | Spelling statistics, lexicon | 307,999 YouTube comments | CC-BY-4.0 according to its card. **Needs a person's review, see below** |
| [nepali_SQuAD](https://huggingface.co/datasets/Bibek1129/nepali_SQuAD) | Method B training pairs | 18,896 contexts, 87,599 questions | CC-BY-4.0 according to its card. The original [SQuAD](https://rajpurkar.github.io/SQuAD-explorer/) is CC BY-SA 4.0, so we treat it as CC BY-SA 4.0 |

**Nepali-Flow-Roman.** The uploader publishes other people's comments, and we could not check that
they had the right to license them. The file has no username column, but 841 texts contain "@". We
commit only word counts for spellings seen at least 5 times, never a comment. If the team decides
against this source, delete the `comments` column and rebuild the lexicon from Aksharantar.

**Not used:** Saugatkafley/Nepali-Roman-Transliteration (row counts match Aksharantar, so it seems
to be a copy), LipiMix data (no licence found), machine-romanized Wikipedia sets (they overlap our
passages). Reddit: no API access yet.

## Spelling lexicon

`data/lexicon/roman_variants.tsv`: 9,988 rows, 7,890 Devanagari words. Columns: word, Roman
spelling, total count, count in comments, count in Aksharantar. Method, checks and limits are in
[spelling_variation.md](spelling_variation.md). The matches were made by a model and contain errors.
Licence: CC-BY-4.0, following its sources.

## Method B training pairs

`data/train/train_pairs.jsonl` (not in git) and `train_passages.jsonl` with the text of each
`pos_pid`. Built by `scripts/data/build_train_pairs.py`.

| | |
|---|---|
| Pairs | 39,011 for 23,721 passages |
| Forms | 19,506 Devanagari, 9,753 ITRANS, 9,752 uroman. All romanized queries go through the noise generator |
| Sources | 31,011 from nepali_SQuAD (at most 2 questions per context), 8,000 Wikipedia title and first passage pairs |
| Dropped | 3,048 contexts and 5,034 questions with foreign letters, repeated words or unusual length; 21 repeated queries |
| Leakage guard | Articles behind any drafted or chosen need are left out (206 articles) |

nepali_SQuAD is machine-translated, so some questions read badly.

**Leakage check:** `lipisetu.eval.leakage_check` found 406 leaking pairs, all from our own development
set (`results/components/leakage.json`). `make train-data` drops them and writes the other 38,605 to
`train_pairs_clean.jsonl`, the only file to train on. The test queries and judgements do not exist yet,
so the check must run again when they do.

## Benchmark

`data/benchmark/needs_draft.jsonl`: 206 information needs, drafted by an AI agent from 206
passages in 14 topics. They are proposals. The team chooses the final needs, and people write and
judge everything after that. See [BENCHMARK_PLAN.md](BENCHMARK_PLAN.md). Counts per form, writers,
kappa, collection dates and the consent statement will be added when the data exists.
