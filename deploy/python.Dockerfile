# Two images: `annotation` (small) and `backend` (adds PyTorch and the embedding model).
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.11-slim AS base
COPY --from=uv /uv /usr/local/bin/uv
RUN useradd --create-home --uid 1000 app && mkdir /app /state && chown app /app /state
USER app
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_COMPILE_BYTECODE=1 \
    HF_HOME=/app/.hf PATH=/app/.venv/bin:$PATH
# Packages and models first, so a code change does not download them again.
COPY --chown=app pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/home/app/.cache/uv,uid=1000 \
    uv sync --locked --no-dev --no-install-project --extra api

FROM base AS annotation
COPY --chown=app configs ./configs
COPY --chown=app lipisetu ./lipisetu
COPY --chown=app annotation ./annotation
COPY --chown=app data/samples ./data/samples
RUN --mount=type=cache,target=/home/app/.cache/uv,uid=1000 \
    uv sync --locked --no-dev --extra api

FROM base AS backend
ARG EXTRAS="--extra api --extra dense"
RUN --mount=type=cache,target=/home/app/.cache/uv,uid=1000 \
    uv sync --locked --no-dev --no-install-project $EXTRAS
COPY --chown=app deploy/download_models.py ./deploy/
COPY --chown=app configs/query.yaml ./configs/
RUN python deploy/download_models.py query
COPY --chown=app configs/retrieval.yaml ./configs/
RUN python deploy/download_models.py dense
# Everything needed is in the image now, so never ask the internet at startup.
ENV HF_HUB_OFFLINE=1
COPY --chown=app configs ./configs
COPY --chown=app lipisetu ./lipisetu
COPY --chown=app backend ./backend
COPY --chown=app data/samples ./data/samples
RUN --mount=type=cache,target=/home/app/.cache/uv,uid=1000 \
    uv sync --locked --no-dev $EXTRAS
