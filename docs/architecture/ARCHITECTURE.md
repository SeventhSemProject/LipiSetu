# LipiSetu architecture

*Owner: Bishesh. Last updated 31 December 2026 (owners only).*

LipiSetu answers questions typed in Devanagari, Romanized Nepali or Nepali mixed with
English, using Nepali Wikipedia. This document describes how the parts fit together.

**Status words used here:** *built* means the code is in the repo and tested. *Planned*
means it is agreed but does not exist yet.

## 1. Goals and limits

**Goals**
- The same question finds the same passages in any script.
- The demo and the benchmark run the same query code, so benchmark results describe the demo.
- Every result can be rebuilt from raw data with `make all`.

**Not goals**
- New model architectures, or training a transformer from scratch ([ADR 0002](adr/0002-no-transformer-from-scratch.md)).
- Sources other than Nepali Wikipedia, or user accounts in the demo.

**Limits**
- 16 days, ending 15 January 2027.
- The demo runs on a CPU. GPU work is one training job on a free Kaggle or Colab GPU.
- Search must answer in under 2 seconds.

## 2. System context

```mermaid
flowchart LR
  user([Person with a question]) -->|any script| app[LipiSetu web app]
  app -->|passages and a cited answer| user
  writer([Query writers and judges]) --> tool[Annotation tool]
  tool -->|queries and judgements| bench[(LipiSetu-Bench)]
  wiki[(Nepali Wikipedia dump)] --> app
  hub[(Hugging Face Hub)] -->|models| app
  gpu[Free GPU, run by a person] -->|fine-tuned model| hub
```

## 3. Containers

```mermaid
flowchart TB
  subgraph compose[Docker Compose, planned]
    ui[Frontend<br/>React, Vite] --> api[Backend<br/>FastAPI]
    ann[Annotation tool<br/>SQLite]
  end
  api --> engine[Engine<br/>lipisetu.pipeline.engine]
  engine --> query[Query processor<br/>lipisetu.query]
  engine --> ret[Retrievers<br/>lipisetu.retrieval, planned]
  engine --> rag[Answers<br/>lipisetu.rag, planned]
  ret --> idx[(Indexes in models/)]
  engine --> pas[(passages.jsonl)]
  ann --> bench[(data/benchmark/)]
```

The backend stays thin: it validates requests, calls the engine, and logs timings.

## 4. The three lanes and the query path

### Lane 1: corpus and index

```mermaid
flowchart LR
  dump[(Wikipedia dump<br/>1 Dec 2026)] --> ext[Extract text] --> norm[normalize] --> split[Split into passages] --> p[(passages.jsonl)]
  p --> wc[Count words] --> counts[(word_counts.tsv)]
  p --> fold[fold and split into words] --> bm[(BM25 indexes:<br/>raw, stem, char 4-grams)]
  p --> enc[e5 encoder] --> faiss[(FAISS index)]
```

Built: everything up to `passages.jsonl` (in pull request 4) and `word_counts.tsv`.
Planned: the BM25 and FAISS indexes.

### Lane 2: training for Method B (planned)

```mermaid
flowchart LR
  qa[(Nepali question and passage pairs)] --> half{Half and half}
  half -->|50%| dev[Devanagari]
  half -->|50%| rom[ITRANS or uroman<br/>plus spelling noise]
  dev --> pairs[(train_pairs.jsonl)]
  rom --> pairs
  pairs --> leak{Leakage check}
  leak -->|fails| stop[Stop]
  leak -->|passes| ft[Fine-tune multilingual-e5-small<br/>run by a person on a GPU] --> hub[(Hugging Face Hub)]
```

### Lane 3: a query

```mermaid
flowchart LR
  q[Query as typed] --> n[normalize] --> s[Tag each word:<br/>Devanagari, Romanized, English]
  s -->|Romanized, and English by policy| x[IndicXlit<br/>top-k spellings] --> a[A: BM25]
  s -->|Devanagari words| a
  n --> b[B: fine-tuned encoder<br/>and FAISS]
  a --> c[C: rank fusion<br/>k = 60]
  b --> c
  c --> r[Top passages] --> g[Generator, or a sentence<br/>from the top passage] --> out[Devanagari answer<br/>with citations]
```

Built: query processing. Planned: A's BM25 index, B, C and the generator. Until then the
engine uses a mock retriever.

### Evaluation lane (planned)

```mermaid
flowchart LR
  runs[(TREC runs)] --> m[ranx: nDCG@10,<br/>Recall@100, MRR@10]
  qrels[(qrels.tsv)] --> m
  m --> st[Randomization tests,<br/>Holm correction, bootstrap CIs] --> t[Script gap, proxy difference,<br/>recovery] --> tab[(results/tables)]
```

### One `/ask` request, step by step

```mermaid
sequenceDiagram
  participant UI as Frontend
  participant API as Backend
  participant E as Engine
  participant Q as Query processor
  participant R as Retriever
  participant G as Answerer
  UI->>API: POST /ask {query, k, method}
  API->>E: ask(AskRequest)
  E->>Q: process(query)
  Q-->>E: ProcessedQuery
  E->>R: search(ProcessedQuery, k)
  R-->>E: hits
  E->>G: answer(ProcessedQuery, passages)
  alt generator works
    G-->>E: Devanagari answer with citations
  else error
    E->>E: best sentence from the top passage
  end
  E->>E: to_roman(answer)
  E-->>API: AskResponse and timings
  API-->>UI: JSON
```

### Where the data comes from

```mermaid
flowchart LR
  dump[(Wikipedia dump)] --> pas[(passages.jsonl)]
  pas --> needs[(needs.jsonl)]
  needs -->|people write| human[(human queries)]
  human -->|ITRANS, uroman| syn[(synthetic queries)]
  human --> q[(queries.jsonl)]
  syn --> q
  q --> runs[(runs)]
  pas --> runs
  runs -->|top 10 of each| pool[Judging pool] -->|people judge| qrels[(qrels.tsv)]
  runs --> res[(results/)]
  qrels --> res
```

## 5. Modules and owners

| Module | What it does | Owner | State |
|---|---|---|---|
| `lipisetu/contracts` | File and API formats | Bishesh | Built |
| `lipisetu/text` | Normalizer, word splitting, script tagging, Roman display text | Manish | Built |
| `lipisetu/query` | Query processing and transliteration (Method A) | Manish | Built |
| `lipisetu/pipeline` | Engine, mock retrieval, `make` stages | Bishesh | Built |
| `lipisetu/data` | Corpus, romanization, noise, training pairs | Bishesh (training pairs: Shova, benchmark: Bhawana) | Corpus in pull request 4, rest planned |
| `lipisetu/retrieval` | BM25, dense, fusion | Shova (BM25: Manish) | Planned |
| `lipisetu/rag` | Generator and its fallback | Manish | Planned |
| `lipisetu/eval` | Metrics, tests, leakage check, reports | Shova | Planned |
| `backend`, `frontend`, `annotation`, `deploy` | API, web app, annotation tool, Docker | Bhawana | Planned |

## 6. Interfaces

| Call | Used by |
|---|---|
| `lipisetu.text.normalize(text) -> str` | Everyone who stores or shows text |
| `lipisetu.text.fold(text, skip=()) -> str` | Anything that compares words, such as BM25 |
| `lipisetu.text.tokens.words(text) -> list[str]` | BM25, word counts |
| `lipisetu.text.script_id.tag_text(text) -> list[Token]` | Query processor, Reddit filter |
| `lipisetu.text.romanize_display.to_roman(text) -> str` | Engine |
| `lipisetu.query.process(query) -> ProcessedQuery` | Engine and evaluation |
| `Retriever.search(query: ProcessedQuery, k: int) -> list[Hit]` | Engine and evaluation |
| `Answerer.answer(query: ProcessedQuery, passages) -> Answer` | Engine |
| `lipisetu.retrieval.load_retrievers() -> dict[Method, Retriever]` *(planned, Shova)* | Engine |
| `lipisetu.rag.load_answerer() -> Answerer` *(planned, Manish)* | Engine |
| `lipisetu.pipeline.engine.build_engine(mock=False) -> Engine` | Backend, `demo-check` |

What each retriever reads from `ProcessedQuery`:
- `normalized`, the query as typed: plain BM25, dense, Method B.
- `search_text`, every spelling of every word: Method A.

### Normalizing has two levels
`normalize` repairs text and keeps correct Nepali spelling, so its result can be shown.
`fold` also merges spelling variants (सङ्घ and संघ, २०७२ and 2072), so it is only for
comparing. Passages are stored normalized; BM25 folds passages and queries the same way.
See [ADR 0008](adr/0008-two-level-normalizer.md).

### Settings

| File | Contents |
|---|---|
| `configs/app.yaml` | Passage files the engine loads |
| `configs/query.yaml` | Transliteration model, `top_k`, `english_policy`, word-count weight |
| `configs/retrieval.yaml` | Analyzers, encoder, fusion (starting values, Shova) |
| `configs/rag.yaml` | Generator, passages per answer, timeout (starting values, Manish) |
| `configs/noise.yaml` | Spelling-noise probabilities (planned, Bishesh) |

### Files

| Path | In git | Made by |
|---|---|---|
| `data/raw/`, `data/corpus/`, `data/train/` | No | `make data`, `make train-data` |
| `data/samples/`, `data/benchmark/`, `data/lexicon/` | Yes | Bishesh; benchmark: Bhawana, annotation tool |
| `models/` | No | `make index` |
| `results/` | Yes | `make eval`; `results/components/` by `scripts/text/` |

## 7. Speed budget

`/search` must take less than 2 seconds on a laptop CPU.

| Stage | Budget | Measured |
|---|---|---|
| Normalize and tag | 10 ms | Under 3 ms on example queries |
| Transliterate 8 new words | 100 ms | 17.8 ms median, 22.0 ms p95 (`results/components/transliteration.json`) |
| BM25 | 200 ms | Not measured |
| Encode the query and search FAISS | 500 ms | Not measured |
| Fusion, snippets, JSON | 100 ms | Not measured |
| Spare | about 1 s | |

Measurements are from the development PC (Intel i7-11700K, 4 threads), which is faster than
most laptops. Answer generation is reported separately and stops after 15 seconds.

## 8. When something fails

| Problem | What happens | State |
|---|---|---|
| Transliteration model missing or offline | Roman words are searched as typed; `transliterator_ok` is false | Built |
| Requested method not loaded | The engine uses the next one (C → A → BM25) and reports `method_used` | Built |
| Generator fails | Best sentence from the top passage, `answer_type: extractive` | Built |
| Generator is slow, or cites nothing | Same fallback, inside the answerer | Planned (Manish) |
| No passage matches | A fixed Nepali message, with no citations | Built |
| No GPU for training | Method B uses the base e5 model, and the report says so | Planned |
| A pipeline stage has no code yet | `make` names the missing file and its owner | Built |

The fallback order is only for the demo. The evaluation calls each retriever directly, so a
result is never reported under the wrong method.

## 9. How the parts perform so far

| Part | Test | Result |
|---|---|---|
| Script tagger | 2,079 Romanized Nepali and 1,940 English words not used in training, no context | 93.5% and 96.3% correct |
| Transliteration | 4,101 Aksharantar Nepali test words | Right word first 71.5%, in the top 3 85.2% |

Sources: `results/components/script_id.json` and `results/components/transliteration.json`.
These are single-word tests on public data. They say nothing yet about search quality on
queries typed by people.

## 10. Decisions

| ADR | Decision |
|---|---|
| [0001](adr/0001-stack.md) | Python 3.11, uv, FastAPI, React |
| [0002](adr/0002-no-transformer-from-scratch.md) | No transformer from scratch |
| [0003](adr/0003-bm25-library.md) | BM25 with `bm25s` |
| [0004](adr/0004-transliterator.md) | IndicXlit through CTranslate2 |
| [0005](adr/0005-generator.md) | Generator: pending |
| [0006](adr/0006-corpus-size.md) | At most 50,000 passages |
| [0007](adr/0007-pool-depth.md) | Judge the top 10 of every run |
| [0008](adr/0008-two-level-normalizer.md) | A normalizer with two levels |

Contract versions are in [CHANGELOG.md](CHANGELOG.md).
