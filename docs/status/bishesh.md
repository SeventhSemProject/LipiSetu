# Status: Bishesh (architecture, pipeline, data)

## 1 January 2027

**Done**
- `docs/architecture/ARCHITECTURE.md` now matches the code on `main`. It still called search, answers,
  evaluation, the web app and Docker "planned".
- `make train-data` also downloads the public data, makes the development set and drops leaking pairs
  (issue 18).
- Data card and decision record 0005: brought up to date.
- Checked `main` from a fresh clone: see the pull request for the results.

**Contracts:** no change. Still version 0.1.0.

**Blocked**
- `make all` stops at `baselines` until people have written the queries.
- A fresh clone runs the demo only with `MOCK=1`. Real search needs `make data index`, or a copy of
  `data/corpus/` and `models/`.

**Needs a person**
1. Choose 100-150 needs from `data/benchmark/needs_draft.jsonl` (due 3-4 January).
2. Write the 30 acceptance queries (due 2 January).
3. Put the annotation tool online (due 4 January, `docs/status/bhawana.md`).
4. Turn on branch protection for `main`.
5. Decide where the corpus and indexes may be published, so a new machine can download them.

**Next**
- A download step for the corpus and indexes, once the place is chosen.

## 30 December 2026

**Done**
- Corpus: 44,490 passages from 20,580 articles (dump of 1 December 2026), 500-passage sample.
- Spelling lexicon: 9,988 spellings of 7,890 words, from public data.
- ITRANS and uroman romanization, and a noise generator set from observed spelling. Report:
  `docs/data/spelling_variation.md`.
- Method B training pairs: 39,011.
- 206 draft needs, writer-plan script, and scripts for synthetic queries, judging pools and export.
  Plan: `docs/data/BENCHMARK_PLAN.md`.
- Data card.

**Changed today:** ranges such as "226 to 360 cm" lost their second number in the first corpus
build. Fixed; 172 passages changed and no passage id disappeared. Rebuild if you made a copy.

**Not checked**
- Leakage check: waiting for `lipisetu.eval.leakage_check` (Shova). Do not train before it passes.
- 56 of the 206 draft needs were compared with the full passage. The others were written from the
  passage's opening words.
- The lexicon matches from comments were not checked by hand.

**Blocked**
- Reddit data: no API access.
- Final benchmark files: need human queries, then runs, then judgements.

**Needs a person**
1. Choose 100–150 needs from `data/benchmark/needs_draft.jsonl` (due 4 January).
2. Write the 30 acceptance queries, `tests/acceptance/queries.jsonl` (due 2 January).
3. Agree on writer ids w1–w5 and keep the names outside the repo.
4. Decide whether we may use Nepali-Flow-Roman (YouTube comments, unclear rights). See the data card.
5. Request Reddit API access, or drop that source.

**How to rebuild**
```bash
make data                                        # corpus and sample
make index                                       # word counts, needed by the lexicon
scripts/data/download_public.sh                  # Aksharantar, comments, nepali_SQuAD
uv run python scripts/data/build_lexicon.py      # 45 s, needs the IndicXlit model
uv run python scripts/data/report_spelling.py
make train-data                                  # 20 s
```
