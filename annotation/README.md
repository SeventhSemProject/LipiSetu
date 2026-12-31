# Annotation tool

People write test queries and judge passages here, on a phone or a computer. How to run it:
`deploy/README.md`. Input and output files: `docs/data/BENCHMARK_PLAN.md`.

- `store.py`: the SQLite database. `files.py`: loading tasks and exports. `app.py`: the web
  server. `static/`: the pages, plain JavaScript with no build step.
- Writers see the Nepali description, the form to write, and their own text. The English
  description and the source passage are never copied into the database.
- Queries are saved as typed, apart from extra spaces and Unicode NFC. Spelling help is turned
  off in the text box.
- Stored about a person: pseudonym, hash of the invite code, when they agreed and to which
  version, and region and device if they chose to say.
- If you change the consent text in `static/app.js`, raise `CONSENT_VERSION` in `app.py`.
  Everyone is then asked again.
