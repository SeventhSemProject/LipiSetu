# Status: Bhawana (backend, web app, annotation tool)

## 31 December 2026

**Done** (on `agent/bhawana`)
- Backend: `/search`, `/ask`, `/passage/{pid}`, `/health`, plus `/analyze` (script of each word)
  and `/results` (tables for the about page). Time per stage goes to the log and to a response
  header. Queries are not logged.
- Web app in English and Nepali: search in any script, how each word was read, method selector,
  marked matches, answer with citations, Roman script toggle, compare view, about page.
- Annotation tool: invite code, consent, query writing, judging, admin page, exports, kappa,
  settling disagreements, and deleting one's own data.
- `docker-compose.yml` for all three. How to run and deploy: `deploy/README.md`.
- Pull request: #17. CI passes. The Docker demo also runs on Manish's PC, and passes `demo-check`
  with the three example queries (the team's 30 acceptance queries do not exist yet).

**Known limits**
- Search is in mock mode: 500 sample passages and a stand-in retriever. The web app says so.
- The compare view and method selector work, but in mock mode several methods share the same
  stand-in search. They mean nothing until the real retrievers land.
- Words are marked in passages only when the spelling is exactly the same.
- The annotation tool was tested with made-up entries on a temporary database, not by people.

**Blocked**
- Real search and answers: Shova's retrievers and answerer (issues 11 and 16).
- Loading writing tasks: the team has not chosen `data/benchmark/needs.jsonl` yet.

**Needs a person**
1. **Put the annotation tool online by 4 January.** It needs a public HTTPS address, so a person
   must choose and set it up. We recommend a tunnel to the team PC. Do not use a free Hugging Face
   Space: it loses its data at every restart. Options: `deploy/README.md`.
2. **Set `ADMIN_PASSWORD`** in `.env` (at least 12 characters).
3. **Read the consent text** and check with the supervisor whether anything else is required. It is
   in `annotation/static/app.js`. Change it before the first writer agrees to it.
4. **Check the Nepali wording**, written by an AI agent: `frontend/src/labels.ts` and
   `annotation/static/app.js`.
5. **Agree on what grades 0, 1 and 2 mean.** The tool now says: 0 not relevant, 1 related but does
   not fully answer, 2 answers the need.
6. **Try the annotation tool with two people** on their phones before 4 January.

**Annotation tool URL:** not online yet. Locally: http://localhost:8100

**Next**
- Connect the real retrievers when they land, then measure search time on the full corpus.
- Fix what the first writers report.
