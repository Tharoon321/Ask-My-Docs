"""Reorder candidates with a cross-encoder, using Cohere."""

import logging

from app.core.clients import reranker
from app.core.config import RERANK_MODEL

logger = logging.getLogger(__name__)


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
