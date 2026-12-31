# Status: Manish (architecture and pipeline)

## 30 December 2026

**Done** (all in pull request 3, waiting for review)
- Contracts v0: models, JSON Schemas, examples and a file checker.
- Repo skeleton: dependency groups, configs, `make` targets, issue labels.
- CI: style, tests, contract check, demo check.
- Architecture document with diagrams, and eight decision records. The generator decision is
  pending.
- Text: normalizer, word splitting, script tagger, Roman display text.
- Query: transliteration with cache and top-k, and the query processor.
- Engine with mock retrieval, fallbacks and time per stage.
- Integration tests, and `demo-check` with three example queries.

**Architecture in short**
- The API and the evaluation use the same query code, `lipisetu.query.process`.
- `normalize` is for text people see. `fold` is for comparing words. BM25 needs `fold` on both
  passages and queries.
- The backend calls one object, `lipisetu.pipeline.engine.build_engine()`. It works today with
  `mock=True`.

**Results so far** (single words from public data, not search quality)
- Script tagger: 93.5% of Romanized Nepali words and 96.3% of English words correct.
- Transliteration: right word first 71.5%, in the top 3 85.2%.

**Blocked**
- Walking skeleton in Docker (2 January): needs Bhawana's backend and `docker-compose.yml`
  (issue 12).
- Real retrieval in the engine: needs Shova's retrievers (issue 11).

**Needs a person**
1. Review and merge pull request 3 first. Pull request 4 (Bishesh) includes its earlier
   commits. Then tag it: `git tag contracts-v0 && git push origin contracts-v0`.
2. Write the 30 acceptance queries (10 Devanagari, 10 Romanized, 10 code-mixed) in
   `tests/acceptance/queries.jsonl` by 2 January. The format is in the README there.
3. A Nepali speaker: check `lipisetu/text/function_words.tsv` (common words and their Roman
   spellings) and the expected spellings in `tests/text/test_romanize_display.py`.
4. Turn on branch protection for `main`, requiring the checks `test`, `demo` and `attribution`.

**Known limits**
- The transliteration model is a third-party conversion of IndicXlit. It has not been compared
  with the original (decision record 0004).
- `demo-check` in CI starts only when `data/samples/passages.jsonl` is on the branch.
- Roman display text follows general rules, so some words will look unusual.

**Next**
- Help Bhawana get the walking skeleton running in Docker by 2 January.
- Connect real BM25 and Method A when Shova's code arrives, then measure speed on the full
  corpus.
