"""Time the real engine on the full corpus, one query after another.

python -m lipisetu.eval.speed      writes results/components/search_speed.json

Uses development queries, each once per method. dense and C encode different text (typed and
transliterated), but for Devanagari queries they share a vector, so C is timed first.
"""

import json
import os
import time

import numpy as np

from lipisetu.contracts import SearchRequest
from lipisetu.eval.metrics import read_queries
from lipisetu.eval.run import query_set
from lipisetu.pipeline.engine import build_engine
from lipisetu.query.config import ROOT

OUT = ROOT / "results/components/search_speed.json"
PER_FORM = 50


def main() -> None:
    start = time.perf_counter()
    engine = build_engine()
    report = {
        "passages": len(engine.passages),
        "cpu_threads": os.cpu_count(),
        "load_seconds": round(time.perf_counter() - start, 1),
        "ms": {},
    }
    queries = read_queries(query_set("dev").queries)
    asked = [q for form in ("dev", "rom_noisy") for q in queries if q.form == form]
    asked = asked[:PER_FORM] + asked[-PER_FORM:]
    engine.search(SearchRequest(query="तयारी"))  # the first call also loads things
    for method in reversed(engine.methods):  # C first, see above
        times = []
        for query in asked:
            start = time.perf_counter()
            engine.search(SearchRequest(query=query.text, method=method))
            times.append((time.perf_counter() - start) * 1000)
        found = {"median": np.median(times), "p95": np.percentile(times, 95), "max": max(times)}
        report["ms"][str(method)] = {name: round(float(v), 1) for name, v in found.items()}
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(OUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
