"""Run the offline pipeline, one stage per make target.

python -m lipisetu.pipeline.stages STAGE     data, index, train-data, baselines, methods, eval
python -m lipisetu.pipeline.stages all       every stage, in order
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple

from lipisetu.query.config import ROOT

PASSAGES = "data/corpus/passages.jsonl"
WORD_COUNTS = "models/vocab/word_counts.tsv"
CLEAN_PAIRS = "data/train/train_pairs_clean.jsonl"


class Step(NamedTuple):
    owner: str
    script: str
    """A file relative to the repo root."""
    args: tuple[str, ...] = ()


STAGES: dict[str, tuple[Step, ...]] = {
    "data": (
        Step("Bishesh", "scripts/data/download_wiki.sh"),
        Step("Bishesh", "scripts/data/extract_wiki.py"),
        Step("Bishesh", "scripts/data/build_passages.py"),
        Step("Bishesh", "scripts/data/sample_passages.py"),
    ),
    "index": (
        Step("Bishesh", "lipisetu/pipeline/build_word_counts.py", (PASSAGES, WORD_COUNTS)),
        Step("Shova", "lipisetu/retrieval/build_index.py"),
    ),
    # The leakage check needs the development set, and the training script accepts only clean pairs.
    "train-data": (
        Step("Bishesh", "scripts/data/download_public.sh"),
        Step("Shova", "scripts/data/build_train_pairs.py"),
        Step("Shova", "lipisetu/eval/dev_set.py"),
        Step("Shova", "lipisetu/eval/leakage_check.py", ("--clean", CLEAN_PAIRS)),
    ),
    "baselines": (Step("Shova", "lipisetu/eval/run.py", ("baselines",)),),
    "methods": (Step("Shova", "lipisetu/eval/run.py", ("methods",)),),
    "eval": (Step("Shova", "lipisetu/eval/report.py"),),
}


def command(step: Step) -> list[str]:
    path = Path(step.script)
    if path.suffix == ".sh":
        return ["bash", step.script, *step.args]
    if path.parts[0] == "lipisetu":
        return [sys.executable, "-m", ".".join(path.with_suffix("").parts), *step.args]
    return [sys.executable, step.script, *step.args]


def run(stage: str) -> int:
    """Run a stage. Returns the first exit code that is not 0."""
    missing = [s for s in STAGES[stage] if not (ROOT / s.script).exists()]
    if missing:
        for step in missing:
            print(
                f"{stage}: {step.script} does not exist yet (owner: {step.owner})", file=sys.stderr
            )
        return 2
    for step in STAGES[stage]:
        print(f"[{stage}] {step.script}", flush=True)
        start = time.monotonic()
        code = subprocess.run(command(step), cwd=ROOT).returncode
        if code:
            print(f"[{stage}] {step.script} failed with exit code {code}", file=sys.stderr)
            return code
        print(f"[{stage}] done in {time.monotonic() - start:.0f} s", flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=[*STAGES, "all"])
    chosen = parser.parse_args().stage
    for stage in STAGES if chosen == "all" else [chosen]:
        if code := run(stage):
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
