"""Merge several rankings into one with Reciprocal Rank Fusion (RRF)."""

from app.core.config import RRF_K


def fuse(*rankings: list[dict]) -> list[dict]:
    """Merge rankings using positions, not raw scores.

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
