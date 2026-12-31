# One image for the API and the annotation tool.
FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.11-slim
COPY --from=uv /uv /usr/local/bin/uv
RUN useradd --create-home --uid 1000 app && mkdir /app /state && chown app /app /state
USER app
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_COMPILE_BYTECODE=1 \
    HF_HOME=/app/.hf PATH=/app/.venv/bin:$PATH

# Dependencies first, so a code change does not install them again.
# Dense retrieval also needs: --build-arg EXTRAS="--extra api --extra dense"
ARG EXTRAS="--extra api"
COPY --chown=app pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/home/app/.cache/uv,uid=1000 \
    uv sync --locked --no-dev --no-install-project $EXTRAS

COPY --chown=app configs ./configs
COPY --chown=app lipisetu ./lipisetu
# Put the 13 MB transliteration model in the image, so the demo also starts offline.
RUN python -c "from lipisetu.query.transliterate import IndicXlit; \
from lipisetu.query.config import load_query_config; IndicXlit(load_query_config())"

COPY --chown=app backend ./backend
COPY --chown=app annotation ./annotation
COPY --chown=app data/samples ./data/samples
RUN --mount=type=cache,target=/home/app/.cache/uv,uid=1000 \
    uv sync --locked --no-dev $EXTRAS
