# Results

*Last updated 31 December 2026.*

**There are no benchmark results yet.** People have not written the test queries. Everything
below comes from our development set, which we use only to choose settings. Do not quote these
numbers as answers to RQ1–RQ4.

## Development set

| | |
|---|---|
| Questions | 200 from nepali_SQuAD, translated into Nepali by machine |
| Passages | 10,000: the 200 right ones and 9,800 others |
| Relevant passages | One per question, so other good passages count as wrong |
| Romanized queries | Made by machine: ITRANS, uroman, and a version with spelling noise |
| Not used | Any benchmark need, draft or chosen |

Rebuild: `make train-data`, then

```bash
uv run python -m lipisetu.eval.dev_set
uv run python -m lipisetu.retrieval.build_index --passages data/dev/passages.jsonl
uv run python -m lipisetu.eval.run all --set dev
uv run python -m lipisetu.eval.report --set dev      # writes results/dev/tables/
```

## What we learned from it

nDCG@10, from `results/dev/tables/scores.csv`. The 95% intervals are ±0.065 or narrower, and
are in the same file.

| System | Devanagari | ITRANS | uroman | With spelling noise |
|---|---|---|---|---|
| BM25, whole words | 0.538 | 0.041 | 0.043 | 0.040 |
| BM25, light stemmer | 0.670 | 0.041 | 0.043 | 0.040 |
| BM25, 4-character pieces | 0.689 | 0.033 | 0.039 | 0.039 |
| multilingual-e5-small | 0.668 | 0.020 | 0.019 | 0.039 |
| **A**: transliterate, then BM25 (4-character pieces) | 0.693 | 0.619 | 0.625 | 0.611 |
| e5-small on the transliterated query | 0.663 | 0.547 | 0.540 | 0.556 |
| A fused with e5-small on the typed query | 0.770 | 0.457 | 0.430 | 0.421 |
| **A fused with e5-small on the transliterated query** | 0.761 | 0.690 | 0.686 | 0.683 |

1. **Without a fix, search on Romanized queries almost stops working**, for BM25 and for
   e5-small.
2. **4-character pieces are the best BM25 terms.** They help Method A most (0.437 with whole
   words, 0.611 with pieces, on noisy queries), because a slightly wrong transliteration still
   shares pieces with the right word. They are now the default.
3. **Plain fusion can hurt.** e5-small finds almost nothing for a typed Romanized query, and
   fusing that with A pulls A down from 0.611 to 0.421. If e5-small reads the transliterated query
   instead, fusion helps on every form, Devanagari included.
4. **More than one spelling per word** makes no clear difference with 4-character pieces
   (`e4_ablation.csv`, no change after correction for top 1; top 5 is slightly worse on uroman).
   We keep 3.
5. **English words:** searching them both as typed and in Devanagari scored best here. This is
   weak evidence, because these queries are not real code-mixed text.

## Settings chosen

| Setting | Value | Why |
|---|---|---|
| BM25 terms | 4-character pieces | Point 2 |
| Method C in the demo until Method B exists | A + e5-small on the transliterated query | Point 3 |
| Spellings per word, English policy | 3, both | No better value found |

These were picked on this set, so their scores here are a little too good. The benchmark is the
real test, and it will include the systems that lost.

**For the paper:** the planned Method C is A + B. The demo version above is a different system. It is
reported as `C-translit`, and `C` appears only when Method B has a confirmed model.

## Speed on the team PC

CPU only (16 threads).

**Search**, all 44,490 passages, 100 development queries per method
(`results/components/search_speed.json`). The limit is 2 seconds.

| Method | Median | Slowest |
|---|---|---|
| BM25 | 8 ms | 14 ms |
| A | 9 ms | 16 ms |
| Dense | 22 ms | 35 ms |
| C (demo version) | 32 ms | 66 ms |

Starting the engine takes about 10 seconds. These times are for the engine alone, without the API
and Docker.

**Answers**, 20 development questions with the same five passages, 8 threads
(`results/components/generator_speed.json`). After 15 seconds the demo shows a sentence from the
top passage instead.

| Generator (4-bit) | Median | Slowest | Within 15 s | Answer with citation | Says "not found" |
|---|---|---|---|---|---|
| Gemma 4 E2B | 3.4 s | 4.4 s | 20 of 20 | 18 | 2 |
| Qwen3-4B-Instruct-2507 | 53.3 s | 99.2 s | 1 of 20 | 15 | 5 |

- This says nothing about whether the answers are right. **Two people score them** with
  `results/bakeoff/sheet.tsv`. Each question has its right passage somewhere in the collection, but not
  always in the top five.
- Gemma ran alone on the PC. Other work used the PC during part of the Qwen run, so Qwen's times are
  somewhat too high. An earlier single question on a quiet PC also took 53 s.
- Gemma must run with thinking switched off (`configs/rag.yaml`). Otherwise it reasons in English and
  uses up its 256 tokens before it answers.

## How the benchmark will be scored

- **Main measure:** nDCG@10, with the grade (0, 1, 2) as gain. Also Recall@100, MRR@10, judged@10,
  and nDCG on judged passages only.
- **One value per need.** Several writers of the same need are averaged first.
- **Intervals and tests:** 95% bootstrap over needs, paired randomization tests (10,000 rounds
  each), Holm correction inside each table.
- **Recovery** is shown only when the baseline has a clear gap, meaning the interval of the gap is above
  zero.
- **Kendall's tau** is descriptive, because we have few systems.

When the queries exist: `make baselines methods`, then the judging pools, then `make eval`.
