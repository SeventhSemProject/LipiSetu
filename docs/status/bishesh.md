# Status: Bishesh (data)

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
