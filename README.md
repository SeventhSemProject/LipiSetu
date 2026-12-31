# LipiSetu (लिपि सेतु)

Nepali cross-script retrieval and RAG: ask a question in Devanagari, Romanized Nepali or
Nepali mixed with English, and search Nepali Wikipedia.

Project rules, owners and milestones are in `CLAUDE.md`. Setup notes are in `docs/setup/`.

## Getting started

```bash
make setup             # install everything (CPU only)
make test              # run the tests
make demo-check-local  # ask three questions through the engine, with mock retrieval
make help              # all other commands
```

## Run the demo

You need Docker with Compose. No GPU is needed.

```bash
docker compose up --build      # the first build downloads a few hundred MB
```

| What | Address |
|---|---|
| Web app | http://localhost:3000 |
| API, with its documentation | http://localhost:8000/docs |
| Annotation tool | http://localhost:8100 |

The demo starts in mock mode: a stand-in search over 500 sample passages. For the real indexes,
run `make data index` first, then `MOCK=0 docker compose up --build`. Check a running demo with
`make demo-check`. More settings, and how to run the annotation tool: `deploy/README.md`.

How the parts fit together: `docs/architecture/ARCHITECTURE.md`. File and API formats:
`contracts/README.md`.
