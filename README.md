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

How the parts fit together: `docs/architecture/ARCHITECTURE.md`. File and API formats:
`contracts/README.md`.
