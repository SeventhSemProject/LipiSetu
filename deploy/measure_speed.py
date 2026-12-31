"""Time /search over HTTP on a running demo, one query after another.

docker compose restart backend      (it remembers recent queries, so start fresh)
uv run python deploy/measure_speed.py --queries data/dev/queries.jsonl

Writes results/components/docker_speed.json. The queries are the same as in lipisetu.eval.speed:
50 Devanagari and 50 Romanized development questions, each once per method.
"""

import argparse
import json
import statistics
import time
import urllib.request
from pathlib import Path

OUT = Path("results/components/docker_speed.json")
PER_FORM = 50
FORMS = ("dev", "rom_noisy")


def get(url: str, body: dict | None = None) -> tuple[dict, str]:
    """The JSON reply and the method that answered."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response), response.headers.get("X-Method-Used", "")


def summary(times: list[float]) -> dict[str, float]:
    return {
        "median": round(statistics.median(times), 1),
        "p95": round(statistics.quantiles(times, n=20)[-1], 1),
        "max": round(max(times), 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--queries", type=Path, required=True)
    args = parser.parse_args()

    health, _ = get(args.url + "/health")
    if health["mock"]:
        raise SystemExit("this demo runs in mock mode, so its speed means nothing")
    rows = [json.loads(line) for line in args.queries.read_text(encoding="utf-8").splitlines()]
    queries = {form: [r["text"] for r in rows if r["form"] == form][:PER_FORM] for form in FORMS}

    report: dict = {"passages": health["passages"], "queries_per_form": PER_FORM, "ms": {}}
    # C first: for Devanagari queries it shares its vector with dense, which is then faster.
    for method in reversed(health["methods"]):
        report["ms"][method] = {}
        for form, texts in queries.items():
            times = []
            for text in texts:
                start = time.perf_counter()
                _, used = get(args.url + "/search", {"query": text, "method": method})
                times.append((time.perf_counter() - start) * 1000)
                if used != method:
                    raise SystemExit(f"{method} was answered by {used}")
            report["ms"][method][form] = summary(times)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(OUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
