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
docker compose up --build      # the first build downloads about 1 GB
```

| What | Address |
|---|---|
| Web app | http://localhost:3000 |
| API, with its documentation | http://localhost:8000/docs |
| Annotation tool | http://localhost:8100 |

The demo searches all 44,490 passages. They are not in git, so copy them from a teammate or build
them with `make setup data index` first. To try it without them, run
`MOCK=1 docker compose up --build`.

**Step by step for the team's Windows PC:** `deploy/README.md`. It also covers the settings and the
annotation tool. Check a running demo with `make demo-check`.

How the parts fit together: `docs/architecture/ARCHITECTURE.md`. File and API formats:
`contracts/README.md`. The ideas behind each part, in simple words: `docs/learn/README.md`.
