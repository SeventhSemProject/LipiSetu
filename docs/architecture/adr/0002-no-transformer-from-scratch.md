# 0002: No transformer from scratch

**Status:** accepted, set in `CLAUDE.md` section 6

**Decision.** We fine-tune `intfloat/multilingual-e5-small` for Method B and do not design or
pre-train a transformer.

**Why.** With 16 days and free GPUs, a model trained from scratch would be much weaker than
one that already knows Nepali. Our contribution is the benchmark, the test of synthetic
queries, and a fair comparison of known fixes.

**Consequences.** The only other model we train is the small word classifier in
`lipisetu/text/script_id.py`, a logistic regression over character n-grams.
