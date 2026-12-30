# Setup log

Machine: Manish's PC. All dates are Nepal time.

## 30 December 2026

### Machine
| Item | Value |
|---|---|
| Windows | 11 Pro (10.0.26300) |
| CPU / RAM | Intel i7-11700K / 32 GB (15 GB available to WSL) |
| GPU | NVIDIA RTX 3080 Ti, 12 GB, driver 610.88 |
| Project disk | 1 TB hard drive. Installs and first-time loading are slow |

Do not erase the PC's 256 GB SSD. It holds another Ubuntu system that is in use, and the
only boot partition.

### Installed
Project work happens inside WSL2, Ubuntu 24.04, in `~/projects/`.

| Tool | Version |
|---|---|
| WSL | 3.0.5.0 |
| git / gh | 2.43.0 / 2.108.0 |
| Python / uv | 3.11.18 / 0.14.0 |
| Node.js / pnpm | 22.24.0 / 10.34.10 (nvm 0.40.3) |
| Docker Engine / Compose | 29.10.2 / 5.8.1 |
| pandoc / XeTeX | 3.1.3 / TeX Live 2023 |
| ffmpeg | 6.1.1 |
| Fonts | Noto Sans Devanagari, Noto Serif Devanagari |
| Claude Code | 2.1.358 |

### GPU
No CUDA Toolkit was installed: the PyTorch package includes what it needs. The NVIDIA
Container Toolkit was skipped because the demo runs on CPU.

- PyTorch 2.16.0+cu132 sees the GPU.
- `intfloat/multilingual-e5-small`, 1,000 short sentences, batch size 64: GPU 0.65 s, CPU 1.85 s.
  One run each, while other installs were running, so treat these as rough numbers.
- These libraries import correctly: sentence-transformers 6.3.0, transformers 5.27.1,
  faiss 1.16.1, bm25s 0.3.18, ranx, FastAPI 0.170.6, indic-transliteration.
- The test environment is `~/.venvs/lipisetu-smoke`, outside the repo.

### Other checks
- Nepali PDF through pandoc and XeLaTeX: displays correctly on the page. Text *copied out*
  of the PDF has some letters in the wrong order (पनि comes out as पिन), so check Nepali by
  looking at the page, not by extracting text.
- A new Vite React + TypeScript app installed and built; it was then deleted.
- Each worktree's commit identity was tested, and the commit hook blocks Claude attribution.

### Problems and fixes
| Problem | Fix |
|---|---|
| WSL could not start after installing | Restarted Windows |
| Docker install timed out waiting for other packages | Ran it again with a longer wait |
| Windows clock was 8 hours fast (Ubuntu's was correct) | Synced; checked against internet time |

### Notion
Hub, Milestones (23 rows), Agent Work Board (72 to do, 3 done), Daily Log and five agent pages
are set up. Links are in `docs/setup/NOTION.md`. *Person* fields are empty until teammates
join the workspace.

### Differences from the setup guide
- `.claude/` is not committed. The setting that turns attribution off is in each worktree's
  local `.claude/settings.local.json`. On a new machine, create that file again.
- `data/benchmark/` and `data/lexicon/` are allowed in git, because the project plan
  commits them.

### Not done yet
- IndicXlit check ("sagarmatha" to Nepali)
- MCP servers approved and signed in inside Ubuntu
- Voice for briefing videos
- `main` branch protection
