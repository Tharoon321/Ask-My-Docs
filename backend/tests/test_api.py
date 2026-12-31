"""Runs upload -> ask through the real API and a real in-memory Qdrant.
Only the paid services (Gemini and Cohere) are replaced with fakes."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from google.genai.errors import APIError
from qdrant_client import QdrantClient

from app import generation, main, retrieval, store


def fake_embed(texts):
    # Count a few topic words, so texts about the same topic get similar vectors.
    topics = ["refund", "shipping", "warranty"]
    vectors = []
    for text in texts:
        counts = [float(text.lower().count(topic)) for topic in topics]
        vectors.append(counts + [0.01] * (store.EMBEDDING_SIZE - len(topics)))
    return vectors


def fake_rerank(model, query, documents, top_n):
    return SimpleNamespace(results=[SimpleNamespace(index=i) for i in range(top_n)])


def fake_generate(model, contents, config):
    return SimpleNamespace(text="Five days [1].")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(store, "qdrant", QdrantClient(":memory:"))
    monkeypatch.setattr(store, "embed", fake_embed)
    monkeypatch.setattr(retrieval.reranker, "rerank", fake_rerank)
    monkeypatch.setattr(generation.gemini.models, "generate_content", fake_generate)
    retrieval.reset_keyword_index()
    return TestClient(main.app, raise_server_exceptions=False)


def upload(client, name, text):
    return client.post("/api/documents", json={"name": name, "text": text})


def ask(client, question):
    return client.post("/api/ask", json={"question": question}).json()


def test_upload_then_ask(client):
    upload(client, "refunds.md", "A refund takes five days.")
    upload(client, "shipping.md", "Shipping is free.")
    result = ask(client, "How long does a refund take?")
    assert result["answer"] == "Five days [1]."
    assert result["sources"][0]["document"] == "refunds.md"


def test_second_upload_keeps_the_first_document(client):
    upload(client, "refunds.md", "A refund takes five days.")
    upload(client, "shipping.md", "Shipping is free.")
    assert client.get("/api/documents").json() == ["refunds.md", "shipping.md"]


def test_uploading_again_replaces_the_old_version(client):
    upload(client, "refunds.md", "word " * 1000)
    upload(client, "refunds.md", "A refund takes nine days.")
    chunks = store.load_all_chunks()
    assert [chunk["text"] for chunk in chunks] == ["A refund takes nine days."]


def test_new_upload_is_searchable_after_an_earlier_question(client):
    upload(client, "refunds.md", "A refund takes five days.")
    ask(client, "refund?")
    upload(client, "warranty.md", "The warranty lasts two years.")
    assert ask(client, "warranty?")["sources"][0]["document"] == "warranty.md"


def test_asking_with_no_documents(client):
    result = ask(client, "Anything?")
    assert result["answer"] == generation.NO_ANSWER
    assert result["sources"] == []


def test_blank_input_is_rejected(client):
    assert upload(client, "blank.md", "   ").status_code == 422
    assert client.post("/api/ask", json={"question": ""}).status_code == 422


def test_errors_do_not_leak_details(client, monkeypatch):
    def broken(question):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(main, "find_relevant_chunks", broken)
    response = client.post("/api/ask", json={"question": "hi"})
    assert response.status_code == 500
    assert "secret" not in response.text


def test_gemini_quota_error_gives_a_helpful_message(client, monkeypatch):
    def out_of_quota(**kwargs):
        raise APIError(429, {"error": {"message": "quota exceeded"}})

    monkeypatch.setattr(generation.gemini.models, "generate_content", out_of_quota)
    upload(client, "refunds.md", "A refund takes five days.")
    response = client.post("/api/ask", json={"question": "refund?"})
    assert response.status_code == 503
    assert "Try again" in response.json()["detail"]
