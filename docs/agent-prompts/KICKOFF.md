# LipiSetu — how to launch the five Claude Code agents

## 0. What is in this pack
- `00_SETUP_PROMPT.md` → run this first in Claude Code with the zip: installs and verifies everything (Python, Node.js, git, Docker, GPU/CUDA, MCP servers, Notion log, per-person commit identities).
- `CLAUDE.md` → copy to the repo root. Shared rules every agent follows.
- `agents/01_barosh_research_gap.md` … `agents/05_bhawana_app.md` → one prompt per agent.
- `06_BRIEFING_VIDEO_PROMPT.md` → run the evening before each meeting: makes a narrated briefing video (cloned presenter voice, simple English, Nepali subtitles or Nepali audio), per-agent clips and presenter cheat sheets from git, PRs, status files and Notion.
- This file → setup steps and the human tasks only people can do.

## 1. One-time setup (≈ 30 minutes, one person)

Easiest path: open Claude Code in an empty folder with the zip and paste `00_SETUP_PROMPT.md`. It does everything in this section and more. The commands below are the manual version.

```bash
git clone https://github.com/SeventhSemProject/LipiSetu.git
cd LipiSetu
cp /path/to/pack/CLAUDE.md .
mkdir -p docs/agent-prompts && cp /path/to/pack/agents/*.md docs/agent-prompts/
git add CLAUDE.md docs/agent-prompts && git commit -m "docs: agent context and prompts" && git push

# One worktree and branch per agent, so they never edit the same checkout
for a in barosh manish bishesh shova bhawana; do
  git worktree add ../LipiSetu-$a -b agent/$a
done
```

GitHub settings: protect `main` (require PR + passing CI), install and log in to the
`gh` CLI on each machine (`gh auth login`), so agents can open issues and PRs.

Secrets: create `.env` in each worktree from `.env.example` once Manish commits it
(Reddit API keys, Hugging Face token, optional LLM API key). Never paste keys into chat.

Browser access for agents that read web pages (Barosh, Bishesh), public pages only:

```bash
claude mcp add playwright -- npx @playwright/mcp@latest
```

Do **not** give any agent a logged-in Facebook or other personal account (see
`CLAUDE.md` §4).

## 2. Start the agents (in this order)

Open five terminals, `cd` into each worktree, run `claude`, and paste that agent's prompt
file as the first message.

1. **Manish first** — contracts v0 within ~3 hours unblocks everyone.
2. **Barosh** — at the same time; needs nothing from the others. Gap report v1 by 31 Dec.
3. **Bishesh** — can start the Wikipedia download immediately.
4. **Bhawana** — can start the annotation tool once contracts v0 is merged.
5. **Shova** — can start BM25/dense on a small sample once Bishesh posts `data/samples/`.

Each morning, in each session, say: *"Read CLAUDE.md, all of docs/status/, and your open
issues, then continue your plan and update your status file."*

## 3. Tasks only humans can do (put them on the team calendar)

| When | Task | Who |
|---|---|---|
| 31 Dec | Register a Reddit API app; put keys in `.env` | any one person |
| 31 Dec | Create Hugging Face org `SeventhSemProject`, add tokens | any one person |
| 31 Dec–1 Jan | Review and merge contracts + architecture PRs | team |
| 3 Jan | Pick the best 100–150 information needs from Bishesh's drafts | team |
| 4–8 Jan | **Write queries** in the annotation tool (Devanagari, Romanized, code-mixed); recruit 5–10 friends as extra Romanized writers with consent | everyone |
| 6–7 Jan | Run the Method B notebook on Kaggle/Colab free GPU, push model to HF | one person |
| 8–10 Jan | **Judge relevance** in the tool (20% double-judged) | everyone |
| 10 Jan | Rate 20 RAG answers for the generator choice | two people |
| 11 Jan | Label ~50 hard needs by spelling phenomenon (RQ4) | two people |
| Daily | Merge PRs, read status files, resolve `blocked` issues | rotating |

Agents must not do these themselves: the human queries and judgements are what make
the benchmark valid.

## 4. If something goes wrong
- **Agents conflict on a file:** the owner in `CLAUDE.md` §2 wins; the other opens an issue.
- **Reddit API not approved in time:** continue with public datasets only; note it as a
  limitation.
- **No free GPU:** Method B falls back to the base e5 model plus noise-only evaluation;
  report Method B as future work.
- **Running out of time:** follow the priority tiers in `CLAUDE.md` §3. Cut P2 first
  (Method D, external benchmark, ablations, fine-tuning), then P1 extras. Never cut P0:
  the working demo in Docker that answers in any script with citations.
- **Something breaks `main`:** fix or revert within the hour; `main` must always run
  the demo.

## 5. Daily rhythm until 15 January
- **Morning (15 min, team):** read the Notion board and `make demo-check` result from last
  night; decide today's top priority per agent.
- **Day:** agents work; small PRs merged as soon as CI is green.
- **Evening:** each agent updates Notion and its status file; one person runs
  `make demo-check` on `main` and posts the pass count.
- **Hard dates:** 2 Jan walking skeleton · 5 Jan Romanized queries work · 9 Jan cited
  answers · 12 Jan feature freeze · 13 Jan clean-machine test · 14 Jan v1.0 release.
