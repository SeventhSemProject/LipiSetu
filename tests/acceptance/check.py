"""Send the acceptance queries to the demo. See README.md in this folder.

uv run python tests/acceptance/check.py --url http://localhost:8000
uv run python tests/acceptance/check.py --local
"""

import argparse
import json
import sys
import time
import urllib.request
from collections import Counter
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel

from lipisetu.contracts import AskRequest, AskResponse, SearchRequest, SearchResponse

FOLDER = Path(__file__).parent
SEARCH_LIMIT_S = 2.0
EXPECTED = {"dev": 10, "rom_human": 10, "codemix": 10}

# Sends a request body to a path and returns the raw response body.
Send = Callable[[str, BaseModel], str]


def load_queries() -> list[dict[str, str]]:
    path = FOLDER / "queries.jsonl"
    if not path.exists():
        print("queries.jsonl is not written yet; using the 3 smoke queries")
        path = FOLDER / "smoke.jsonl"
    queries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if path.name == "queries.jsonl" and Counter(q["form"] for q in queries) != EXPECTED:
        sys.exit(f"queries.jsonl must hold {EXPECTED}")
    return queries


def http_sender(url: str) -> Send:
    def send(path: str, body: BaseModel) -> str:
        request = urllib.request.Request(
            url.rstrip("/") + path,
            data=body.model_dump_json().encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read().decode()

    return send


def local_sender() -> Send:
    from lipisetu.pipeline.engine import build_engine

    engine = build_engine(mock=True)

    def send(path: str, body: BaseModel) -> str:
        run = engine.search if path == "/search" else engine.ask
        return run(body).response.model_dump_json()

    return send


def check(send: Send, text: str) -> tuple[list[str], float]:
    """Problems found (empty if the query passes) and the search time in seconds."""
    problems = []
    start = time.perf_counter()
    try:
        found = SearchResponse.model_validate_json(send("/search", SearchRequest(query=text)))
        if not found.results:
            problems.append("no results")
    except Exception as exc:
        problems.append(f"/search failed: {exc}")
    seconds = time.perf_counter() - start
    if seconds > SEARCH_LIMIT_S:
        problems.append(f"/search took {seconds:.1f} s")
    try:
        AskResponse.model_validate_json(send("/ask", AskRequest(query=text)))
    except Exception as exc:
        problems.append(f"/ask failed: {exc}")
    return problems, seconds


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--url")
    target.add_argument("--local", action="store_true", help="no server, mock retrieval")
    args = parser.parse_args()
    send = local_sender() if args.local else http_sender(args.url)

    queries = load_queries()
    passed = 0
    for query in queries:
        problems, seconds = check(send, query["text"])
        passed += not problems
        verdict = "FAIL" if problems else "pass"
        print(f"{verdict} {query['id']:12} {seconds * 1000:6.0f} ms  {query['text']}")
        for problem in problems:
            print(f"     {problem}")
    print(f"demo-check: {passed}/{len(queries)} passed")
    return 0 if passed == len(queries) else 1


if __name__ == "__main__":
    sys.exit(main())
