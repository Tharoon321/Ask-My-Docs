"""The retrieval pipeline: keyword + vector search, then fuse, then rerank."""

from app.core.config import CANDIDATES, TOP_K
from app.rag.fusion import fuse
from app.rag.keyword_search import keyword_search
from app.rag.reranking import rerank
from app.rag.vector_store import vector_search


def find_relevant_chunks(owner: str, question: str, top_k: int = TOP_K) -> list[dict]:
    by_keyword = keyword_search(owner, question, CANDIDATES)
    by_meaning = vector_search(owner, question, CANDIDATES)
    return rerank(question, fuse(by_keyword, by_meaning), top_k)
