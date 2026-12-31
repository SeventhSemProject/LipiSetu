# Benchmark plan

How LipiSetu-Bench v0 is made, step by step. Files are in `data/benchmark/`.

| Step | Who | Input | Output |
|---|---|---|---|
| 1. Draft needs | Agent (done) | Passages | `needs_draft.jsonl`, 206 drafts |
| 2. Choose 100–150 needs | **Team** | Drafts | `needs.jsonl` |
| 3. Plan the writers | Script | `needs.jsonl` | `writer_plan.tsv` |
| 4. Write queries | **People** | Plan, Nepali descriptions | `human_queries.jsonl` |
| 5. Add synthetic forms | Script | Human queries | `queries.jsonl` |
| 6. Merge pools | Script | Runs from Manish and Shova | `judging_tasks.tsv` |
| 7. Judge passages 0, 1 or 2 | **People** | Tasks | `judgements.tsv` |
| 8. Settle disagreements | **People** | Printed list | `settled.tsv` |
| 9. Export | Script | Judgements | `qrels.tsv`, kappa |

## Choosing needs
- The drafts were written by an AI agent from one passage each. Every one names its passage in
  `source_pid`. Check that the passage answers the need, and that the wording is neutral.
- Copy the chosen lines to `needs.jsonl`. You can edit descriptions, but keep `source_pid`.
- Drop needs nobody would search for. Prefer a spread over the 14 topics.
- If a person writes or rewrites a need, note it in a file with `need_id<TAB>writer_id` lines and
  pass it as `--drafted-by`. That person then gets no query for it.

## Writer plan
```bash
uv run python scripts/data/assign_writers.py --writers w1 w2 w3 w4 w5
```
Each need gets four different writers: one Devanagari, two Romanized and one code-mixed. With five
writers and 150 needs, each person writes 120 queries. Writer ids are pseudonyms; the team keeps
the list of names outside the repo.

What a writer sees: **only the Nepali description** and the form to write. Not the English
description, the passage, or other people's queries. English wording would push Romanized writers
toward English. Writers type as they normally would, with no spelling help.

## Synthetic queries
```bash
uv run python scripts/data/export_benchmark.py queries
```
Adds `rom_itrans` and `rom_uroman` versions of each human Devanagari query, without noise, with
`source: "synthetic"`. It also lists needs that still lack a query.

## Pools and judging
```bash
uv run python scripts/data/build_pools.py --judges j1 j2 j3 results/runs/*.trec
uv run python scripts/data/export_benchmark.py qrels
```
The top 10 of every run is merged per need, over all query forms. Judges do not see which system
found a passage. 20% of the pairs go to a second judge. The export stops until people have settled
every disagreement; kappa uses the grades from before that.

File formats (tab-separated, with a header line):
- `writer_plan.tsv`: `need_id form writer_id`
- `judging_tasks.tsv`: `judge_id need_id pid`
- `judgements.tsv`: `judge_id need_id pid grade`
- `settled.tsv`: `need_id pid grade`
