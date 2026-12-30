# Acceptance test

`make demo-check` sends every query to a running demo and checks that:
- `/search` returns at least one result within 2 seconds, valid against the contract;
- `/ask` returns a valid answer, generated or taken from a passage.

`make demo-check-local` does the same without a server, using mock retrieval.

**`queries.jsonl` is written by people.** It needs 30 lines: 10 `dev`, 10 `rom_human` and 10
`codemix`, in the format of `smoke.jsonl`. These queries are never used for tuning. Until the
file exists, the check uses the three example queries from `CLAUDE.md`, stored in
`smoke.jsonl`.
