"""Find the best chunks for a question: keyword + vector search, fuse, rerank."""

import logging
import re

from rank_bm25 import BM25Okapi

from app.config import RERANK_MODEL, reranker
from app.store import load_all_chunks, vector_search

logger = logging.getLogger(__name__)

CANDIDATES = 20  # how many chunks each search contributes
RRF_K = 60  # standard constant; stops the top ranks from dominating

# The keyword index lives in memory and is rebuilt from Qdrant when it is empty.
_keyword_index: tuple[BM25Okapi, list[dict]] | None = None


def reset_keyword_index() -> None:
    """Call after an upload, so the next question sees the new document."""
    global _keyword_index
    _keyword_index = None


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def keyword_search(question: str, limit: int) -> list[dict]:
    """Find the chunks that share words with the question (BM25).

    Words found in most chunks ("the", "is") score about 0, so they are ignored.
    """
    global _keyword_index
    if _keyword_index is None:
        chunks = load_all_chunks()
        if not chunks:
            return []
        _keyword_index = BM25Okapi([tokenize(c["text"]) for c in chunks]), chunks

    bm25, chunks = _keyword_index
    scores = bm25.get_scores(tokenize(question))
    ranked = sorted(zip(scores, chunks), key=lambda pair: pair[0], reverse=True)
    return [chunk for score, chunk in ranked[:limit] if score > 0]


def fuse(*rankings: list[dict]) -> list[dict]:
    """Reciprocal Rank Fusion: merge rankings using positions, not raw scores.

    BM25 scores and cosine similarities use different scales, so they cannot be
    added. Ranks can: every list gives a chunk 1 / (60 + rank) points.
    """
    points: dict[str, float] = {}
    chunks: dict[str, dict] = {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, start=1):
            chunks[chunk["id"]] = chunk
            points[chunk["id"]] = points.get(chunk["id"], 0) + 1 / (RRF_K + rank)

    best_first = sorted(points, key=points.get, reverse=True)
    return [chunks[chunk_id] for chunk_id in best_first]


def rerank(question: str, chunks: list[dict], top_k: int) -> list[dict]:
    """Let a cross-encoder read question and chunk together and reorder them."""
    if not chunks:
        return []
    try:
        response = reranker.rerank(
            model=RERANK_MODEL,
            query=question,
            documents=[chunk["text"] for chunk in chunks],
            top_n=min(top_k, len(chunks)),
        )
    except Exception:
        # Reranking improves quality but is optional, so keep answering without it.
        logger.exception("Reranking failed, using the fused order")
        return chunks[:top_k]
    return [chunks[result.index] for result in response.results]


def find_relevant_chunks(question: str, top_k: int = 5) -> list[dict]:
    by_keyword = keyword_search(question, CANDIDATES)
    by_meaning = vector_search(question, CANDIDATES)
    return rerank(question, fuse(by_keyword, by_meaning), top_k)
