"""The LipiSetu API. It validates requests, calls the shared engine and logs timings.

uvicorn --factory backend.app:create_app --port 8000

It searches all passages with the real indexes. With MOCK=1 it searches the sample passages with
a stand-in retriever, and needs no other files.
"""

import csv
import json
import logging
import os
import time
from collections.abc import Callable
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
from lipisetu.retrieval import NotBuilt

# Uvicorn sets this logger up, so the lines appear in `docker compose logs`.
log = logging.getLogger("uvicorn.error")

TABLES = ROOT / "results/tables"
NO_DATA = """
The search data is missing: {problem}
Copy data/corpus/ and models/ from a teammate, or build them with `make data index`.
To try the demo without them, set MOCK=1. More: deploy/README.md
"""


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


def start_engine(load_engine: Callable[[bool], Engine], mock: bool) -> Engine:
    """Load everything and use each method once, so that the first visitor does not wait."""
    try:
        engine = load_engine(mock)
    except (FileNotFoundError, NotBuilt) as exc:
        raise SystemExit(NO_DATA.format(problem=exc)) from exc
    process("namaste")  # the model that /analyze uses
    for method in engine.methods:
        engine.search(SearchRequest(query="namaste", method=method))
    names = ", ".join(engine.methods)
    log.info("ready: mock=%s, %d passages, methods %s", mock, len(engine.passages), names)
    return engine


def create_app(
    load_engine: Callable[[bool], Engine] = build_engine, tables: Path = TABLES
) -> FastAPI:
    mock = os.environ.get("MOCK", "0") == "1"
    engine = start_engine(load_engine, mock)
    app = FastAPI(title="LipiSetu API")

    @app.get("/health")
    def health() -> Health:
        return Health(status="ok", mock=mock, methods=engine.methods, passages=len(engine.passages))

    @app.post("/search")
    def search(request: SearchRequest, response: Response) -> SearchResponse:
        started = time.perf_counter()
        outcome = engine.search(request)
        report("/search", outcome, request.method.value, started, response)
        return outcome.response

    @app.post("/ask")
    def ask(request: AskRequest, response: Response) -> AskResponse:
        started = time.perf_counter()
        outcome = engine.ask(request)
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
        found = engine.passages.get(pid)
        if found is None:
            raise HTTPException(404, f"no passage {pid}")
        return found

    @app.get("/results")
    def results() -> list[ResultTable]:
        """The evaluation tables in results/tables/, for the about page."""
        return read_tables(tables)

    return app
