"""The LipiSetu API. It validates requests, calls the shared engine and logs timings.

MOCK=1 uvicorn --factory backend.app:create_app --port 8000

MOCK=1 searches the sample passages with a stand-in retriever. MOCK=0 loads the real indexes.
"""

import csv
import json
import logging
import os
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response

from backend.models import Analysis, AnalyzeRequest, Health, ResultTable, TokenInfo
from lipisetu.contracts import (
    AskRequest,
    AskResponse,
    Passage,
    SearchRequest,
    SearchResponse,
)
from lipisetu.pipeline.engine import Engine, Outcome, build_engine
from lipisetu.query import process
from lipisetu.query.config import ROOT

# Uvicorn sets this logger up, so the lines appear in `docker compose logs`.
log = logging.getLogger("uvicorn.error")

TABLES = ROOT / "results/tables"


def read_tables(folder: Path) -> list[ResultTable]:
    """Every CSV file in the folder, as text. Empty if there are no results yet."""
    tables = []
    for path in sorted(folder.glob("*.csv")):
        with path.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))
        if rows:
            tables.append(ResultTable(name=path.stem, columns=rows[0], rows=rows[1:]))
    return tables


def report(path: str, outcome: Outcome, wanted: str, started: float, response: Response) -> None:
    """Log the time per stage, and tell the client in headers. The query is never logged."""
    total = (time.perf_counter() - started) * 1000
    stages = outcome.timings_ms | {"total": total}
    used = outcome.method_used.value
    log.info(
        "timing %s",
        json.dumps(
            {
                "path": path,
                "method": wanted,
                "method_used": used,
                "ms": {stage: round(ms, 1) for stage, ms in stages.items()},
            }
        ),
    )
    response.headers["X-Method-Used"] = used
    response.headers["Server-Timing"] = ", ".join(f"{s};dur={ms:.1f}" for s, ms in stages.items())


def create_app(
    load_engine: Callable[[bool], Engine] = build_engine, tables: Path = TABLES
) -> FastAPI:
    mock = os.environ.get("MOCK", "0") == "1"
    loaded: dict[str, Engine] = {}

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        loaded["engine"] = load_engine(mock)
        process("namaste")  # loads the model /analyze uses, so the first visitor does not wait
        yield

    app = FastAPI(title="LipiSetu API", lifespan=lifespan)

    @app.get("/health")
    def health() -> Health:
        engine = loaded["engine"]
        return Health(status="ok", mock=mock, methods=engine.methods, passages=len(engine.passages))

    @app.post("/search")
    def search(request: SearchRequest, response: Response) -> SearchResponse:
        started = time.perf_counter()
        outcome = loaded["engine"].search(request)
        report("/search", outcome, request.method.value, started, response)
        return outcome.response

    @app.post("/ask")
    def ask(request: AskRequest, response: Response) -> AskResponse:
        started = time.perf_counter()
        outcome = loaded["engine"].ask(request)
        report("/ask", outcome, request.method.value, started, response)
        return outcome.response

    @app.post("/analyze")
    def analyze(request: AnalyzeRequest) -> Analysis:
        """The script of each word, and its Devanagari spellings, for the web app."""
        query = process(request.query)
        return Analysis(
            detected_script=query.detected_script,
            tokens=[
                TokenInfo(text=t.text, tag=t.tag.value, candidates=list(t.candidates))
                for t in query.tokens
            ],
            transliterator_ok=query.transliterator_ok,
        )

    @app.get("/passage/{pid}")
    def passage(pid: str) -> Passage:
        found = loaded["engine"].passages.get(pid)
        if found is None:
            raise HTTPException(404, f"no passage {pid}")
        return found

    @app.get("/results")
    def results() -> list[ResultTable]:
        """The evaluation tables in results/tables/, for the about page."""
        return read_tables(tables)

    return app
