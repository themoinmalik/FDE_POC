"""Minimal RAG: chunk markdown docs, index with BM25, retrieve with citations.

Pure Python on purpose (no numpy / vector DB needed). To upgrade to semantic search,
implement `Embedder` (e.g. Gemini embeddings) and blend its scores with BM25 -- see README.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

POLICY_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"
_STOP = {"a", "an", "the", "is", "are", "of", "to", "in", "and", "or", "for", "on",
         "be", "can", "my", "i", "it", "that", "this", "with", "do", "how", "what"}


def tokenize(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOP]


@dataclass
class Chunk:
    source: str    # file name, used as the citation
    heading: str   # section heading
    text: str


def chunk_markdown(path: Path) -> list[Chunk]:
    """Split a markdown file into one chunk per '## ' section."""
    chunks: list[Chunk] = []
    heading, buf = path.stem, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            if buf and "".join(buf).strip():
                chunks.append(Chunk(path.name, heading, "\n".join(buf).strip()))
            heading, buf = line[3:].strip(), []
        elif not line.startswith("# "):
            buf.append(line)
    if buf and "".join(buf).strip():
        chunks.append(Chunk(path.name, heading, "\n".join(buf).strip()))
    return chunks


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        # heading words are weighted by repeating them
        self.docs = [tokenize(c.heading) * 2 + tokenize(c.text) for c in chunks]
        self.avgdl = sum(map(len, self.docs)) / max(len(self.docs), 1)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[float, Chunk]]:
        q = tokenize(query)
        scored = []
        for chunk, doc in zip(self.chunks, self.docs):
            tf, score = Counter(doc), 0.0
            for t in q:
                if t in tf:
                    denom = tf[t] + self.k1 * (1 - self.b + self.b * len(doc) / self.avgdl)
                    score += self.idf[t] * tf[t] * (self.k1 + 1) / denom
            if score > 0:
                scored.append((score, chunk))
        return sorted(scored, key=lambda x: -x[0])[:k]


_index: BM25Index | None = None


def get_index(policy_dir: Path = POLICY_DIR) -> BM25Index:
    global _index
    if _index is None or policy_dir != POLICY_DIR:
        chunks = [c for p in sorted(policy_dir.glob("*.md")) for c in chunk_markdown(p)]
        idx = BM25Index(chunks)
        if policy_dir != POLICY_DIR:
            return idx
        _index = idx
    return _index


def search_policies(query: str, k: int = 3) -> list[dict]:
    """Return top-k policy passages with citations."""
    return [
        {"source": c.source, "section": c.heading, "text": c.text, "score": round(s, 3)}
        for s, c in get_index().search(query, k)
    ]
