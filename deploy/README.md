# Running the demo

## On this Windows PC

The project and Docker live inside Ubuntu (WSL) on this PC. The search data and the built demo are
already there.

**Start**
1. Open the Windows Start menu, type `Ubuntu`, and open it. A black window appears.
2. Copy these two lines into it, one at a time, and press Enter after each:
   ```bash
   cd ~/projects/LipiSetu-bhawana
   docker compose up -d --wait
   ```
3. Wait until every line says `Healthy`. This took half a minute when we tested it. It takes longer after
   the PC was restarted.
4. Open **http://localhost:3000** in your normal Windows browser (Chrome, Edge or Firefox).
5. Keep the Ubuntu window open while you use the demo. Windows may stop Ubuntu when its last
   window closes.

**Use:** type a question, or press one of the examples. Try the same question in *Compare*.

**Stop:** in the Ubuntu window, in the same folder:
```bash
docker compose down
```
Never add `-v` to this command: that deletes what writers entered in the annotation tool.

**If something goes wrong**

| What you see | What to do |
|---|---|
| The browser says it cannot connect | Look at `docker compose ps`. All three lines must say `healthy`. If the list is empty, start again from step 2 |
| `Cannot connect to the Docker daemon` | Close all Ubuntu windows, wait ten seconds, open Ubuntu again |
| `The search data is missing` | You are in a folder without the data. See "Search data" below |
| `port is already allocated` | The demo is already running, perhaps from another folder. Just open the page |
| The page shows a yellow "Demo mode" line | It was started with `MOCK=1`. Stop it and start again without it |
| Anything else | `docker compose logs backend` shows the last messages. Send them to Bhawana |

After new code was merged, add `--build` once: `docker compose up -d --build --wait`.

## Search data

The passages and indexes are too big for git. The demo needs these files:

| Folder | What | Size |
|---|---|---|
| `data/corpus/` | All 44,490 passages | 112 MB |
| `models/index/`, `models/cache/`, `models/vocab/` | BM25 indexes, passage vectors, word counts | 307 MB |

Copy them from a folder on this PC that has them. This never changes the original:
```bash
cp -rn ~/projects/LipiSetu-bhawana/data/corpus/. data/corpus/
cp -rn ~/projects/LipiSetu-bhawana/models/. models/
```
On another computer, build them with `make setup data index`. That downloads the Wikipedia dump and
takes much longer.

To try the demo without any data: `MOCK=1 docker compose up --build`. It searches 500 sample
passages with a simple stand-in, and the page says so.

## Services and settings

| Service | Port | Code |
|---|---|---|
| `frontend` | 3000 | `frontend/`, served by nginx, which passes `/api/` to the backend |
| `backend` | 8000 | `backend/`. The API is described at http://localhost:8000/docs |
| `annotation` | 8100 | `annotation/` |

Settings go in `.env` or in front of the command:

| Name | Default | Meaning |
|---|---|---|
| `MOCK` | `0` | `0`: real search in all passages. `1`: stand-in search in the sample |
| `EXTRAS` | `--extra api --extra dense` | Python packages in the backend image. `--extra api` leaves out PyTorch: a much smaller image, with only BM25 and Method A |
| `ADMIN_PASSWORD` | empty | Admin page of the annotation tool, at least 12 characters |
| `RAG_GENERATOR` | empty | Which model writes answers. Empty: a sentence from the top passage |

Method B shows "Not ready yet" until its fine-tuned model exists.

## Without Docker

```bash
uv sync --extra api --extra dense
uv run uvicorn --factory backend.app:create_app --port 8000            # needs the search data
cd frontend && npm ci && npm run dev                                   # port 3000
ADMIN_PASSWORD=... uv run uvicorn --factory annotation.app:create_app --port 8100
```

## Answers written by a model (off)

By default the answer is a sentence from the top passage. **Keep it that way until two people have
scored the model's answers** (`results/bakeoff/sheet.tsv`). Nobody has checked yet whether they are
right.

To try Gemma 4 E2B, start a second program that runs the model:
```bash
RAG_GENERATOR=gemma4-e2b GGUF_DIR=~/projects/LipiSetu-shova/models/gguf \
  docker compose --profile answers up -d --wait
```
- `GGUF_DIR` is the folder with `gemma-4-E2B_q4_0-it.gguf` (3.2 GB, from
  https://huggingface.co/google/gemma-4-E2B-it-qat-q4_0-gguf, licence Apache-2.0).
- In our test the first question took too long and got a sentence from the top passage instead. The
  next two answers took 5 to 8 seconds.
- If the model is slow (more than 15 seconds) or fails, the demo always falls back in that way.
- To switch it off: `docker compose --profile answers down`, then start the demo normally.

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
