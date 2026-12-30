"""Policy retrieval: chunks policy documents by section and ranks them with a vector index.

The embedding is a deterministic hashed TF-IDF vector (unigrams + bigrams, 1024 dims, cosine
similarity). It needs no model download, so the prototype runs offline. `embed()` is the one place to
swap in a real embedding model (for example Azure OpenAI embeddings plus pgvector).
"""
from __future__ import annotations

import json
import math
import re
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DIM = 1024
STOP = set(
    "a an and are as at be by for from has have in is it of on or that the this to was were with without".split()
)
SECTION_RE = re.compile(r"^## \[(?P<id>[A-Z0-9-]+)\]\s+(?P<title>.+)$", re.MULTILINE)


@dataclass(frozen=True)
class Chunk:
    id: str
    policy_id: str
    policy_title: str
    section: str
    text: str
    cpts: tuple[str, ...]


def tokenize(text: str) -> list[str]:
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]
    return words + [f"{a}_{b}" for a, b in zip(words, words[1:])]


def _bucket(token: str) -> int:
    return zlib.crc32(token.encode("utf-8")) % DIM


def _counts(text: str) -> np.ndarray:
    v = np.zeros(DIM, dtype=np.float32)
    for tok in tokenize(text):
        v[_bucket(tok)] += 1.0
    return v


class PolicyIndex:
    def __init__(self, policy_dir: Path, criteria_dir: Path):
        self.chunks: list[Chunk] = []
        self.policies: dict[str, dict] = {}
        self._criteria: dict[str, list[dict]] = {}
        for path in sorted(Path(policy_dir).glob("*.md")):
            self._load_policy(path)
        for path in sorted(Path(criteria_dir).glob("*.json")):
            self._criteria[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        self._build_matrix()

    def _load_policy(self, path: Path) -> None:
        raw = path.read_text(encoding="utf-8")
        _, front, body = raw.split("---", 2)
        meta: dict = {}
        for line in front.strip().splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
        cpts = tuple(str(c) for c in json.loads(meta["cpt"]))
        policy = {"policy_id": meta["policy_id"], "title": meta["title"], "cpts": cpts}
        self.policies[policy["policy_id"]] = policy
        matches = list(SECTION_RE.finditer(body))
        for i, m in enumerate(matches):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
            text = body[m.end():end].strip()
            self.chunks.append(
                Chunk(m["id"], policy["policy_id"], policy["title"], m["title"].strip(), text, cpts)
            )

    def _build_matrix(self) -> None:
        counts = np.stack([_counts(f"{c.section}. {c.text}") for c in self.chunks])
        df = (counts > 0).sum(axis=0)
        n = len(self.chunks)
        self._idf = (np.log((1 + n) / (1 + df)) + 1.0).astype(np.float32)
        self._matrix = self._normalize(counts * self._idf)

    @staticmethod
    def _normalize(m: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(m, axis=-1, keepdims=True)
        norms[norms == 0] = 1.0
        return m / norms

    def policy_for_cpt(self, cpt: str) -> dict | None:
        for p in self.policies.values():
            if cpt in p["cpts"]:
                return p
        return None

    def criteria_for(self, policy_id: str) -> list[dict]:
        return self._criteria.get(policy_id, [])

    def get_chunk(self, chunk_id: str) -> Chunk | None:
        return next((c for c in self.chunks if c.id == chunk_id), None)

    def search(self, query: str, cpt: str | None = None, top_k: int = 8) -> list[tuple[Chunk, float]]:
        q = self._normalize((_counts(query) * self._idf)[None, :])[0]
        scores = self._matrix @ q
        order = np.argsort(-scores)
        results = []
        for idx in order:
            chunk = self.chunks[int(idx)]
            if cpt is not None and cpt not in chunk.cpts:
                continue
            results.append((chunk, float(scores[idx])))
            if len(results) >= top_k:
                break
        return results
