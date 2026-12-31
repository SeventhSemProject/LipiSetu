# 0001: Stack

**Status:** accepted, 30 December 2026

**Decision.** Use the defaults from `CLAUDE.md`: Python 3.11, `uv`, `ruff`, `pytest`, pydantic,
FastAPI, React with Vite and TypeScript, and Docker Compose. PyTorch is always the CPU build.

**Why.** The team set these up and tested them. The demo must run without a GPU, and the CPU
build of PyTorch avoids a large CUDA download.

**Consequences**
- Dependencies are in groups (`api`, `data`, `dense`, `eval`, `train`), so CI and a BM25-only
  demo do not install PyTorch.
- GPU training uses the PyTorch that Kaggle or Colab provides, not this lock file.
