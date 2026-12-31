# Running and deploying

`docker compose up --build` starts three services from the repo root:

| Service | Port | Code |
|---|---|---|
| `frontend` | 3000 | `frontend/`, served by nginx, which passes `/api/` to the backend |
| `backend` | 8000 | `backend/` |
| `annotation` | 8100 | `annotation/` |

Settings go in `.env` or in front of the command:

| Name | Default | Meaning |
|---|---|---|
| `MOCK` | `1` | `1`: sample passages and stand-in search. `0`: the real indexes in `models/` |
| `EXTRAS` | `--extra api` | Python packages in the image. Dense retrieval needs `--extra api --extra dense` |
| `ADMIN_PASSWORD` | empty | Admin page of the annotation tool, at least 12 characters |

## Without Docker

```bash
MOCK=1 uv run uvicorn --factory backend.app:create_app --port 8000
cd frontend && npm ci && npm run dev                                   # port 3000
ADMIN_PASSWORD=... uv run uvicorn --factory annotation.app:create_app --port 8100
```

## Annotation tool

1. Put `ADMIN_PASSWORD=...` in `.env` and start the service: `docker compose up -d --build annotation`.
2. When the team has chosen `data/benchmark/needs.jsonl`, make the plan:
   `uv run python scripts/data/assign_writers.py --writers w1 w2 w3 w4 w5`.
3. Open `/admin` (user name `admin`). Press **Load tasks**, then add each person by pseudonym
   (`w1`, not a name). The code appears once. Send it to that person privately, and keep the
   list of names outside the repo.
4. For judging, make `judging_tasks.tsv` with `scripts/data/build_pools.py` and press
   **Load tasks** again. Loading replaces unfinished tasks and never changes finished ones.
   Use the same ids for judges as for writers (`--judges w1 w2 w3`), so one code does both.
5. The tool writes `human_queries.jsonl`, `judgements.tsv` and `settled.tsv` to `data/benchmark/`
   every night at 01:00 Nepal time, or when you press **Write exports**. After that, run
   `scripts/data/export_benchmark.py`, which makes `queries.jsonl` and `qrels.tsv`.

The database is in the Docker volume `lipisetu_annotation`. `docker compose down -v` deletes it,
so never use `-v` once writers have started.

Withdrawing deletes a person's queries and grades at once. The exported files still hold them
until the next export. If they were already committed, export again and commit.

### Putting it online
Writers use their own phones, so the tool needs a public HTTPS address. A person must do this,
because it needs an account and opens the tool to the internet.

| Option | For | Against |
|---|---|---|
| **A tunnel to the team PC** (for example Cloudflare Tunnel) | Free, data stays on our PC, nothing to move | The PC must stay on from 4 to 10 January |
| A small cloud VM with Docker | Always on | Needs a payment card; data must be copied back |
| Free Hugging Face Space | Easy | **Not for this tool:** its disk is erased at every restart, unless storage is paid for |

We recommend the tunnel, pointed at `http://localhost:8100` only.
