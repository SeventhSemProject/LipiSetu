# 0003: BM25 library

**Status:** accepted, 30 December 2026

**Decision.** Use `bm25s`, with our own word splitting.

**Why.** It is a small Python package with no server or Java, so it fits in the Docker demo.
It accepts text that is already split into words. That matters because Python's `\w` breaks
Nepali words at vowel signs; `lipisetu.text.tokens.words` does not.

**Considered.** Elasticsearch and Pyserini need Java. `rank_bm25` is simpler, but it scores
every passage in Python for each query.

**Consequences.** Shova builds three indexes (whole words, light stemmer, character 4-grams)
over the output of `fold`. Its speed on our corpus is not measured yet.
