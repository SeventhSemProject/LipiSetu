"""Build the search indexes. Anything already built is kept.

python -m lipisetu.retrieval.build_index                 everything in configs/retrieval.yaml
python -m lipisetu.retrieval.build_index --no-dense      BM25 only, without PyTorch
"""

import argparse
import time
from pathlib import Path

from lipisetu.retrieval.loading import Library, corpus_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--passages", type=Path, default=corpus_path())
    parser.add_argument("--no-dense", action="store_true")
    parser.add_argument("--dense", nargs="+", metavar="MODEL", help="default: the demo's models")
    args = parser.parse_args()

    library = Library(args.passages)
    dense = library.config.dense
    models = args.dense or [m for m in (dense.default, dense.method_b) if m]
    jobs = [(f"bm25 {a}", library.build_bm25, a) for a in library.config.bm25.analyzers]
    if not args.no_dense:
        jobs += [(f"dense {m}", library.build_dense, m) for m in models]
    for label, build, name in jobs:
        start = time.monotonic()
        built = build(name)
        print(f"{label}: {f'{time.monotonic() - start:.0f} s' if built else 'already built'}")


if __name__ == "__main__":
    main()
