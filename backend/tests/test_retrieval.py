from app import retrieval

A, B, C = ({"id": name, "text": name, "document": "doc"} for name in "abc")


def test_chunk_found_by_both_searches_wins():
    assert retrieval.fuse([A, B], [C, B])[0] == B


def test_fuse_removes_duplicates():
    assert retrieval.fuse([A], [A]) == [A]


def test_keyword_search_finds_exact_terms(monkeypatch):
    chunks = [
        {"id": "1", "text": "Error E404 means the page is missing"},
        {"id": "2", "text": "Refunds take five days"},
        {"id": "3", "text": "Shipping is free on Mondays"},
    ]
    monkeypatch.setattr(retrieval, "load_all_chunks", lambda: chunks)
    retrieval.reset_keyword_index()
    assert retrieval.keyword_search("what is e404?", limit=5)[0]["id"] == "1"
    retrieval.reset_keyword_index()


def test_rerank_falls_back_to_fused_order(monkeypatch):
    def broken_rerank(**kwargs):
        raise ConnectionError("Cohere is down")

    monkeypatch.setattr(retrieval.reranker, "rerank", broken_rerank)
    assert retrieval.rerank("question", [A, B, C], top_k=2) == [A, B]
