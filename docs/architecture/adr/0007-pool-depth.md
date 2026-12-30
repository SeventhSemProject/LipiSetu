# 0007: Judging pool depth

**Status:** accepted, 30 December 2026

**Decision.** People judge the top 10 passages of every run, baselines and Methods A to C, with
grades 0, 1 and 2. A second person also judges 20% of the pairs.

**Why.** The main measure is nDCG@10, so with a depth of 10 every passage it counts is judged.
A deeper pool would take more judging than five people can do between 8 and 10 January.

**Consequences**
- Recall@100 counts only passages that some system put in its top 10, so it is less reliable
  than nDCG@10. Reports must say so.
- A run added after judging can contain unjudged passages. Report judged@10 with it, and nDCG
  computed on judged passages only.
