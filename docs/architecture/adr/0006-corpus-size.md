# 0006: Corpus size limit

**Status:** accepted, 30 December 2026

**Decision.** Use at most about 50,000 passages from one frozen Nepali Wikipedia dump
(1 December 2026).

**Why.** Every passage must be embedded, possibly on a CPU and more than once while we develop.
`CLAUDE.md` and the data plan set the limit at what a CPU can embed in about an hour.

**Consequences.** Bishesh's full corpus is 44,487 passages, so nothing has to be left out. The
one-hour embedding time is an estimate; Shova measures it when building the index.
