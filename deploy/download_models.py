"""Put the models named in configs/ into the image, so the demo starts without the internet.

download_models.py query     the transliteration model (13 MB)
download_models.py dense     the embedding models the demo uses (about 0.5 GB)
"""

import importlib.util
import sys
from pathlib import Path

import yaml
from huggingface_hub import snapshot_download

CONFIGS = Path("configs")


def settings(name: str) -> dict:
    return yaml.safe_load((CONFIGS / name).read_text(encoding="utf-8"))


def main(part: str) -> None:
    if part == "query":
        model = settings("query.yaml")["transliterator"]
        snapshot_download(model["repo"], revision=model["revision"])
        return
    if importlib.util.find_spec("sentence_transformers") is None:
        print("the dense packages are not installed, so no embedding model is needed")
        return
    dense = settings("retrieval.yaml")["dense"]
    for name in {dense["default"], dense["method_b"]} - {None}:
        model = dense["models"][name]
        if not Path(model["repo"]).is_dir():
            snapshot_download(
                model["repo"],
                revision=model["revision"],
                ignore_patterns=["onnx/*", "openvino/*", "*.bin"],
            )


if __name__ == "__main__":
    main(sys.argv[1])
