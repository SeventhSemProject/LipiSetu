"""Schema export and file validation.

python -m lipisetu.contracts.files export            write contracts/*.schema.json
python -m lipisetu.contracts.files check PATH...     validate files or folders
"""

import argparse
import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

from pydantic import ValidationError

from lipisetu.contracts.api import AskRequest, AskResponse, SearchRequest, SearchResponse
from lipisetu.contracts.base import Contract
from lipisetu.contracts.records import Need, Passage, Query, TrainPair
from lipisetu.contracts.trec import Qrel, RunLine, parse_qrel, parse_run_line

SCHEMA_DIR = Path(__file__).resolve().parents[2] / "contracts"

SCHEMAS: dict[str, type[Contract]] = {
    "passage": Passage,
    "need": Need,
    "query": Query,
    "train_pair": TrainPair,
    "qrel": Qrel,
    "run_line": RunLine,
    "search_request": SearchRequest,
    "search_response": SearchResponse,
    "ask_request": AskRequest,
    "ask_response": AskResponse,
}

# File name -> line parser. *.trec files are runs.
LINE_FORMATS: dict[str, Callable[[str], Contract]] = {
    "passages.jsonl": Passage.model_validate_json,
    "needs.jsonl": Need.model_validate_json,
    "queries.jsonl": Query.model_validate_json,
    "train_pairs.jsonl": TrainPair.model_validate_json,
    "qrels.tsv": parse_qrel,
}
UNIQUE_KEYS = {"passages.jsonl": "pid", "needs.jsonl": "need_id", "queries.jsonl": "qid"}


def schema_text(name: str) -> str:
    schema = SCHEMAS[name].model_json_schema()
    schema = {"$schema": "https://json-schema.org/draft/2020-12/schema", **schema}
    return json.dumps(schema, ensure_ascii=False, indent=2) + "\n"


def export() -> None:
    SCHEMA_DIR.mkdir(exist_ok=True)
    for name in SCHEMAS:
        (SCHEMA_DIR / f"{name}.schema.json").write_text(schema_text(name), encoding="utf-8")


def _parser(path: Path) -> Callable[[str], Contract] | None:
    return parse_run_line if path.suffix == ".trec" else LINE_FORMATS.get(path.name)


def check_file(path: Path) -> list[str]:
    """Return error messages for one file (empty if valid)."""
    if path.suffix == ".json":
        try:
            SCHEMAS[path.stem].model_validate_json(path.read_text(encoding="utf-8"))
        except ValidationError as exc:
            return [f"{path}: {exc}"]
        return []

    parse = _parser(path)
    if parse is None:
        return [f"{path}: no contract for this file name"]
    errors: list[str] = []
    seen: set[str] = set()
    key = UNIQUE_KEYS.get(path.name)
    with path.open(encoding="utf-8") as lines:
        for number, line in enumerate(lines, start=1):
            if not line.strip():
                errors.append(f"{path}:{number}: empty line")
                continue
            try:
                record = parse(line)
            except ValueError as exc:
                errors.append(f"{path}:{number}: {exc}")
                continue
            if key:
                value = getattr(record, key)
                if value in seen:
                    errors.append(f"{path}:{number}: duplicate {key} {value}")
                seen.add(value)
    return errors


def _has_contract(path: Path) -> bool:
    return _parser(path) is not None or (path.suffix == ".json" and path.stem in SCHEMAS)


def find_files(path: Path) -> Iterator[Path]:
    """A file as given, or every file with a known contract under a folder."""
    if path.is_dir():
        yield from (p for p in sorted(path.rglob("*")) if p.is_file() and _has_contract(p))
    else:
        yield path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("export")
    commands.add_parser("check").add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    if args.command == "export":
        export()
        return 0

    errors: list[str] = []
    for path in (p for given in args.paths for p in find_files(given)):
        found = check_file(path)
        print(f"{'FAIL' if found else 'ok  '} {path}")
        errors += found
    print("\n".join(errors), file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
