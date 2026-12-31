# Status: Bhawana (backend, web app, annotation tool)

## 31 December 2026, evening: real search in the demo

**Done**
- `docker compose up` now searches all 44,490 passages with BM25, dense, Method A and Method C. The
  stand-in search runs only with `MOCK=1`. CI uses that, because the passages are not in git.
- Missing search data gives a plain message that says what to copy or build.
- Method B shows "Not ready yet" in the web app until its model exists.
- `deploy/README.md`: how to start, open and stop the demo on this Windows PC. Checked: the page and
  the API answer from Windows.
- Checked in a real browser (headless Chromium): every method and the compare view, each with one
  Devanagari, one Romanized and one mixed question.
- Search time in Docker (`results/components/docker_speed.json`), 100 development questions, slowest
  search per method: BM25 15 ms, A 19 ms, dense 32 ms, C 65 ms. The limit is 2 seconds. The backend
  uses about 1.2 GB of memory.
- Answers are sentences from the top passage. Gemma 4 E2B can be switched on, and I tested that it
  runs. It stays off until people have scored its answers.

**What I saw (three example questions, not a measurement)**
- For the Romanized question, BM25 finds unrelated pages and Method C finds pages about
  Sagarmatha.
- For "Mount Everest kati height cha?", Method C puts Everest Marathon first, so the answer is about
  the marathon. The page about the mountain comes fifth. Told Shova in issue 19.

**Needs a person**
- Everything under "Needs a person" below is still open. The annotation tool is due on 4 January.
- The 30 acceptance queries do not exist yet, so `make demo-check` still uses three examples.

**Next**
- Pull request: #21.
- Swap in Method B when a person has trained it. Fix what the first writers report.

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
- Words are marked in passages only when the spelling is exactly the same.
- The annotation tool was tested with made-up entries on a temporary database, not by people.

**Blocked**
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
