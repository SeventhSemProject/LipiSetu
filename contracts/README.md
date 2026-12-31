# Contracts v0

Every file and API body that passes between owners has one format, defined in
`lipisetu/contracts/` (pydantic). The JSON Schemas here are generated from those models.

| Format | Model | Schema |
|---|---|---|
| `passages.jsonl` | `Passage` | `passage.schema.json` |
| `needs.jsonl` | `Need` | `need.schema.json` |
| `queries.jsonl` | `Query` | `query.schema.json` |
| `train_pairs.jsonl` | `TrainPair` | `train_pair.schema.json` |
| `qrels.tsv` | `Qrel` | `qrel.schema.json` (parsed fields) |
| `*.trec` runs | `RunLine` | `run_line.schema.json` (parsed fields) |
| `POST /search` | `SearchRequest`, `SearchResponse` | `search_*.schema.json` |
| `POST /ask` | `AskRequest`, `AskResponse` | `ask_*.schema.json` |

```python
from lipisetu.contracts import Passage

passage = Passage.model_validate_json(line)
line = passage.model_dump_json()
```

Check your files: `uv run python -m lipisetu.contracts.files check data/samples`

## Rules the schemas cannot show
The pydantic models enforce these too, so validate with them, not only with the schemas.
- `rom_itrans` and `rom_uroman` queries are always `synthetic` with `writer_id: null`. All
  other forms are always `human` with a pseudonymous `writer_id`.
- `created_at` includes a time zone.
- Results have ranks 1, 2, 3, … and no repeated `pid`. Every citation is one of the results.
- `pid`, `need_id` and `qid` are unique in their file.

## Choices made in v0
- `method` is `bm25`, `dense`, `A`, `B` or `C`. `bm25` and `dense` search the query as typed.
- `transliterations` holds whole-query Devanagari versions, best first. It is empty when
  nothing was transliterated.
- `detected_script` is `devanagari`, `romanized`, `english`, `mixed` or `unknown`.
- Unknown fields are rejected.

`examples/` holds one valid example of each format. The text is made up to show the format
and is not project data.

To change a contract, edit the models, run `make contracts`, bump `CONTRACTS_VERSION`, and add
a line to `docs/architecture/CHANGELOG.md`. Only Bishesh changes contracts.
