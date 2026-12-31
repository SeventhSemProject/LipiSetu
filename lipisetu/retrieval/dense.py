"""Search with sentence embeddings. Needs the `dense` packages (PyTorch, FAISS)."""

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from lipisetu.pipeline.interfaces import Hit
from lipisetu.query import ProcessedQuery
from lipisetu.query.config import ROOT
from lipisetu.retrieval.config import DenseModel
from lipisetu.retrieval.corpus import Corpus

CHUNK = 2048


class Encoder:
    """One embedding model, with the prefixes it was trained with."""

    def __init__(self, settings: DenseModel, threads: int | None = None) -> None:
        import torch
        from sentence_transformers import SentenceTransformer

        if threads:
            torch.set_num_threads(threads)
        local = ROOT / settings.repo
        self.settings = settings
        self._model = SentenceTransformer(
            str(local) if local.is_dir() else settings.repo,
            revision=None if local.is_dir() else settings.revision,
            device="cpu",
        )
        self._model.max_seq_length = settings.max_tokens

    def _encode(self, texts: Sequence[str], prefix: str) -> np.ndarray:
        return self._model.encode(
            [prefix + t for t in texts],
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False,
        ).astype(np.float32)

    def queries(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts, self.settings.query_prefix)

    def passages(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts, self.settings.passage_prefix)


def cache_folder(cache_dir: Path, name: str, settings: DenseModel, fingerprint: str) -> Path:
    """Changes with the model, its settings and the passages, so old vectors are never reused."""
    key = hashlib.sha256(settings.model_dump_json().encode()).hexdigest()[:8]
    return cache_dir / f"{name}-{key}-{fingerprint}"


def embed_corpus(encoder: Encoder, corpus: Corpus, folder: Path) -> np.ndarray:
    """Passage vectors, from the cache if they are there. A stopped run continues where it was."""
    done = folder / "vectors.npy"
    if done.exists():
        return np.load(done)
    folder.mkdir(parents=True, exist_ok=True)
    parts = []
    for start in range(0, len(corpus.texts), CHUNK):
        part = folder / f"part-{start:07d}.npy"
        if not part.exists():
            vectors = encoder.passages(corpus.texts[start : start + CHUNK])
            unfinished = part.with_suffix(".tmp.npy")
            np.save(unfinished, vectors)
            unfinished.rename(part)
            print(f"  {min(start + CHUNK, len(corpus.texts))}/{len(corpus.texts)}", flush=True)
        parts.append(part)
    vectors = np.concatenate([np.load(p) for p in parts])
    (folder / "pids.json").write_text(json.dumps(corpus.pids), encoding="utf-8")
    np.save(folder / "vectors.tmp.npy", vectors)
    (folder / "vectors.tmp.npy").rename(done)
    for part in parts:
        part.unlink()
    return vectors


class DenseIndex:
    """Exact search by cosine similarity. 45,000 passages are too few to need an approximation."""

    def __init__(self, encoder: Encoder, vectors: np.ndarray, pids: Sequence[str]) -> None:
        import faiss

        if len(vectors) != len(pids):
            raise ValueError(f"{len(vectors)} vectors for {len(pids)} passages")
        self._encoder = encoder
        self._pids = pids
        self._recent: dict[str, np.ndarray] = {}
        self._index = faiss.IndexFlatIP(vectors.shape[1])
        self._index.add(vectors)

    @classmethod
    def load(cls, encoder: Encoder, folder: Path) -> "DenseIndex":
        pids = json.loads((folder / "pids.json").read_text(encoding="utf-8"))
        return cls(encoder, np.load(folder / "vectors.npy"), pids)

    def remember(self, texts: Sequence[str]) -> None:
        """Encode queries in one batch, which is much faster than one by one."""
        new = [t for t in dict.fromkeys(texts) if t not in self._recent]
        if len(self._recent) + len(new) > max(4096, len(new)):
            self._recent.clear()
            new = list(dict.fromkeys(texts))
        if new:
            self._recent |= {
                t: v[None, :] for t, v in zip(new, self._encoder.queries(new), strict=True)
            }

    def search_text(self, text: str, k: int) -> list[Hit]:
        # /search and then /ask need the same vector, so recent ones are kept.
        self.remember([text])
        scores, found = self._index.search(self._recent[text], min(k, len(self._pids)))
        return [Hit(self._pids[i], float(s)) for s, i in zip(scores[0], found[0], strict=True)]


class DenseRetriever:
    """transliterated=True encodes the best Devanagari version of the query, if there is one."""

    def __init__(self, index: DenseIndex, transliterated: bool) -> None:
        self._index = index
        self._transliterated = transliterated

    def _text(self, query: ProcessedQuery) -> str:
        if self._transliterated and query.transliterations:
            return query.transliterations[0]
        return query.normalized

    def prepare(self, queries: Sequence[ProcessedQuery]) -> None:
        self._index.remember([self._text(q) for q in queries])

    def search(self, query: ProcessedQuery, k: int) -> list[Hit]:
        return self._index.search_text(self._text(query), k)
