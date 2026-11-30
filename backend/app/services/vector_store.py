"""In-memory vector store with deterministic fallback embeddings."""

from __future__ import annotations

import hashlib
import math
import re
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.core.config import settings
from app.schemas.domain import PolicyChunk

TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)*")


def deterministic_embed(text: str, dim: int = settings.EMBEDDING_DIM) -> np.ndarray:
    """
    Generate a deterministic L2-normalized embedding using unigram + bigram
    feature hashing so retrieval works reliably with zero external API keys.
    """
    vec = np.zeros(dim, dtype=np.float32)
    tokens = TOKEN_RE.findall(text.lower())
    if not tokens:
        return vec

    features = list(tokens)
    for i in range(len(tokens) - 1):
        features.append(f"{tokens[i]}_{tokens[i + 1]}")

    for feat in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        val = int.from_bytes(digest, "little")
        idx = val % dim
        sign = 1.0 if ((val >> 1) & 1) == 0 else -1.0
        # Weight longer domain tokens slightly higher than stop-words
        weight = 1.0 + min(len(feat), 12) * 0.08
        vec[idx] += sign * weight

    norm = float(np.linalg.norm(vec))
    if norm > 0.0:
        vec /= norm
    return vec


class VectorStore:
    """Fast in-memory dense vector index with cosine similarity search."""

    def __init__(self, dim: int = settings.EMBEDDING_DIM) -> None:
        self.dim = dim
        self.chunks: List[PolicyChunk] = []
        self.matrix: Optional[np.ndarray] = None
        self.chunk_map: Dict[str, PolicyChunk] = {}

    def clear(self) -> None:
        self.chunks.clear()
        self.matrix = None
        self.chunk_map.clear()

    def add_chunks(self, chunks: List[PolicyChunk]) -> None:
        """Embed and index a batch of PolicyChunk objects."""
        if not chunks:
            return
        vectors = [deterministic_embed(f"{c.section_title} {c.text}", self.dim) for c in chunks]
        new_mat = np.vstack(vectors)
        self.chunks.extend(chunks)
        for c in chunks:
            self.chunk_map[c.chunk_id] = c

        if self.matrix is None:
            self.matrix = new_mat
        else:
            self.matrix = np.vstack([self.matrix, new_mat])

    def search(
        self,
        query: str,
        top_k: int = settings.DEFAULT_TOP_K,
        policy_id: Optional[str] = None,
    ) -> List[Tuple[PolicyChunk, float]]:
        """Return top-K chunks sorted by cosine similarity."""
        if self.matrix is None or not self.chunks:
            return []

        q_vec = deterministic_embed(query, self.dim)
        scores = self.matrix @ q_vec

        # Keyword overlap boost for exact clause IDs or rare domain terms
        q_tokens = set(TOKEN_RE.findall(query.lower()))

        results: List[Tuple[PolicyChunk, float]] = []
        for idx, chunk in enumerate(self.chunks):
            if policy_id and chunk.policy_id != policy_id:
                continue
            cos_sim = float(scores[idx])
            c_tokens = set(TOKEN_RE.findall(f"{chunk.section_title} {chunk.text}".lower()))
            overlap = len(q_tokens & c_tokens) / max(1, len(q_tokens))
            blended = max(0.0, min(1.0, 0.72 * max(0.0, cos_sim) + 0.28 * overlap))
            results.append((chunk, round(blended, 4)))

        results.sort(key=lambda item: item[1], reverse=True)
        return results[:top_k]
