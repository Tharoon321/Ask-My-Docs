from threading import Thread

from app.rag import keyword_search, reranking
from app.rag.fusion import fuse

A, B, C = ({"id": name, "text": name, "document": "doc"} for name in "abc")


def test_chunk_found_by_both_searches_wins():
    assert fuse([A, B], [C, B])[0] == B


def test_fuse_removes_duplicates():
    assert fuse([A], [A]) == [A]


def test_keyword_search_finds_exact_terms(monkeypatch):
    chunks = [
        {"id": "1", "text": "Error E404 means the page is missing"},
        {"id": "2", "text": "Refunds take five days"},
        {"id": "3", "text": "Shipping is free on Mondays"},
    ]
    monkeypatch.setattr(keyword_search, "load_chunks", lambda owner: chunks)
    found = keyword_search.keyword_search("me", "what is e404?", limit=5)
    assert found[0]["id"] == "1"


def test_upload_during_an_index_build_is_not_missed(monkeypatch):
    saved = ["alpha one", "beta two", "gamma three"]
    upload = Thread(target=keyword_search.reset_keyword_index, args=["me"])

    def load_chunks(owner):
        chunks = [{"id": text, "text": text} for text in saved]
        if len(saved) == 3:  # an upload finishes just after the chunks were read
            saved.append("warranty four")
            upload.start()
        return chunks

    monkeypatch.setattr(keyword_search, "load_chunks", load_chunks)
    keyword_search.keyword_search("me", "alpha", limit=5)
    upload.join()
    assert keyword_search.keyword_search("me", "warranty", limit=5)


def test_rerank_falls_back_to_fused_order(monkeypatch):
    def broken_rerank(**kwargs):
        raise ConnectionError("Cohere is down")

    monkeypatch.setattr(reranking.reranker, "rerank", broken_rerank)
    assert reranking.rerank("question", [A, B, C], top_k=2) == [A, B]
