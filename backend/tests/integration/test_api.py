"""Runs upload -> ask through the real API. See conftest.py for what is faked."""

import pytest
from fastapi.testclient import TestClient
from google.genai.errors import APIError
from sqlalchemy import select

from app.core.database import Chunk, Database
from app.main import app
from app.rag import embeddings, generation, keyword_search
from app.rag.prompts import NO_ANSWER
from app.services import questions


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
    with Database() as db:
        assert db.scalars(select(Chunk.text)).all() == ["A refund takes nine days."]


def test_failed_upload_keeps_the_old_version(client, monkeypatch):
    upload(client, "refunds.md", "A refund takes five days.")
    # Without a vector, the database refuses it after the old version was deleted.
    monkeypatch.setattr(embeddings, "embed", lambda texts: [None] * len(texts))
    assert upload(client, "refunds.md", "A refund takes nine days.").status_code == 500
    with Database() as db:
        assert db.scalars(select(Chunk.text)).all() == ["A refund takes five days."]


def test_vector_search_ranks_by_meaning(client):
    # Neither question shares a word with a document, so only the vectors can match.
    upload(client, "shipping.md", "Preshipping costs nothing.")
    upload(client, "warranty.md", "Underwarranty repairs cost nothing.")
    for question, best in [("shipping?", "shipping.md"), ("warranty?", "warranty.md")]:
        assert ask(client, question)["sources"][0]["document"] == best


def quota_error(period):
    details = {"details": [{"quotaId": f"EmbedContentRequestsPer{period}-FreeTier"}]}
    return APIError(429, {"error": details})


def test_long_document_waits_for_the_minute_limit(client, monkeypatch):
    working_embed = embeddings.embed
    results = [None, quota_error("Minute"), None, None]  # the second batch fails once
    waits = []

    def limited_embed(texts):
        if error := results.pop(0):
            raise error
        return working_embed(texts)

    monkeypatch.setattr(embeddings, "embed", limited_embed)
    monkeypatch.setattr(embeddings.time, "sleep", waits.append)
    words = " ".join(f"word{i}" for i in range(20_000))
    assert upload(client, "long.md", words).json()["chunks"] == 125
    assert waits == [embeddings.WAIT_SECONDS]
    with Database() as db:
        texts = db.scalars(select(Chunk.text).order_by(Chunk.id)).all()
    assert len(texts) == 125
    assert texts[-1].endswith("word19999")


def test_used_up_daily_limit_fails_straight_away(client, monkeypatch):
    def out_of_quota(texts):
        raise quota_error("Day")

    monkeypatch.setattr(embeddings, "embed", out_of_quota)
    monkeypatch.setattr(embeddings.time, "sleep", lambda seconds: pytest.fail("waited"))
    assert upload(client, "refunds.md", "A refund takes five days.").status_code == 503


def test_documents_survive_a_restart(client, new_visitor):
    upload(client, "refunds.md", "A refund takes five days.")
    keyword_search._indexes.clear()  # memory is lost
    with TestClient(app):  # the startup code runs again
        assert client.get("/api/documents").json() == ["refunds.md"]
        assert ask(client, "refund?")["sources"][0]["document"] == "refunds.md"


def test_binary_file_is_refused(client):
    response = upload(client, "photo.md", "PNG\x00\x01")
    assert response.status_code == 422
    assert "text file" in response.json()["detail"]


def test_new_upload_is_searchable_after_an_earlier_question(client):
    upload(client, "refunds.md", "A refund takes five days.")
    ask(client, "refund?")
    upload(client, "warranty.md", "The warranty lasts two years.")
    assert ask(client, "warranty?")["sources"][0]["document"] == "warranty.md"


def test_deleted_document_is_gone_from_both_searches(client):
    upload(client, "a/refunds.md", "A refund takes five days.")
    ask(client, "refund?")
    assert client.delete("/api/documents/a/refunds.md").status_code == 204
    assert client.get("/api/documents").json() == []
    assert ask(client, "refund?")["sources"] == []


def test_asking_with_no_documents(client):
    result = ask(client, "Anything?")
    assert result["answer"] == NO_ANSWER
    assert result["sources"] == []


def test_blank_input_is_rejected(client):
    assert upload(client, "blank.md", "   ").status_code == 422
    assert client.post("/api/ask", json={"question": ""}).status_code == 422


def test_errors_do_not_leak_details(client, monkeypatch):
    def broken(owner, question):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(questions, "find_relevant_chunks", broken)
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
