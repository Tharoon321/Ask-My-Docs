"""Find chunks that share exact words with the question (BM25).

Each user has their own index. It lives in memory and is rebuilt from the
database when it is missing.
"""

import re
from collections import OrderedDict
from threading import Lock

from rank_bm25 import BM25Okapi

from app.rag.vector_store import load_chunks

MAX_INDEXES = 50  # the least recently used index is dropped to save memory

_indexes: OrderedDict[str, tuple[BM25Okapi, list[dict]]] = OrderedDict()

# Held while an index is built. An upload that finishes in the meantime waits, then
# removes the index, so an outdated one can't stay behind.
_lock = Lock()


def reset_keyword_index(owner: str) -> None:
    """Call after a change, so the owner's next question sees it."""
    with _lock:
        _indexes.pop(owner, None)


def get_index(owner: str) -> tuple[BM25Okapi, list[dict]] | None:
    with _lock:
        if owner not in _indexes:
            chunks = load_chunks(owner)
            if not chunks:
                return None
            _indexes[owner] = BM25Okapi([tokenize(c["text"]) for c in chunks]), chunks
            if len(_indexes) > MAX_INDEXES:
                _indexes.popitem(last=False)
        _indexes.move_to_end(owner)
        return _indexes[owner]


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def keyword_search(owner: str, question: str, limit: int) -> list[dict]:
    """Rank the owner's chunks by BM25 score.

    Words found in most chunks ("the", "is") score about 0, so they are ignored.
    """
    index = get_index(owner)
    if index is None:
        return []
    bm25, chunks = index
    scored = zip(bm25.get_scores(tokenize(question)), chunks, strict=True)
    ranked = sorted(scored, key=lambda pair: pair[0], reverse=True)
    return [chunk for score, chunk in ranked[:limit] if score > 0]
