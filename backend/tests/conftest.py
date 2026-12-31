"""Shared fixtures. The API and the database are real. Only the paid
services, Gemini and Cohere, are replaced with fakes."""

import os

# Set before the app is imported, so a developer's .env can't change the tests.
os.environ.update(
    APP_ENV="production",
    DATABASE_URL="sqlite://",
    SIGNUP_CODE="",
    CLIENT_IP_HEADER="",
)

from types import SimpleNamespace  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import EMBEDDING_SIZE  # noqa: E402
from app.core.database import Base, Database, make_engine  # noqa: E402
from app.main import app  # noqa: E402
from app.rag import (  # noqa: E402
    embeddings,
    generation,
    keyword_search,
    reranking,
)

PASSWORD = "seven purple kettles"


def fake_embed(texts):
    # Count a few topic words, so texts about the same topic get similar vectors.
    topics = ["refund", "shipping", "warranty"]
    vectors = []
    for text in texts:
        counts = [float(text.lower().count(topic)) for topic in topics]
        vectors.append(counts + [0.01] * (EMBEDDING_SIZE - len(topics)))
    return vectors


def fake_rerank(model, query, documents, top_n):
    return SimpleNamespace(results=[SimpleNamespace(index=i) for i in range(top_n)])


def fake_generate(model, contents, config):
    return SimpleNamespace(text="Five days [1].")


@pytest.fixture(autouse=True)
def fresh_keyword_indexes():
    keyword_search._indexes.clear()


@pytest.fixture
def database(tmp_path):
    # CI also runs the tests on Postgres, by setting TEST_DATABASE_URL.
    sqlite = f"sqlite:///{(tmp_path / 'test.db').as_posix()}"
    engine = make_engine(os.getenv("TEST_DATABASE_URL") or sqlite)
    Database.configure(bind=engine)
    Base.metadata.drop_all(engine)
    yield
    engine.dispose()


@pytest.fixture
def new_visitor(monkeypatch, database):
    """Call it to get a browser that isn't logged in. Each one has its own cookies."""
    monkeypatch.setattr(embeddings, "embed", fake_embed)
    monkeypatch.setattr(reranking.reranker, "rerank", fake_rerank)
    monkeypatch.setattr(generation.gemini.models, "generate_content", fake_generate)

    # https, because the session cookie is refused on plain http.
    def open_browser():
        return TestClient(
            app, base_url="https://testserver", raise_server_exceptions=False
        )

    with open_browser():  # runs the startup code, which creates the tables
        yield open_browser


@pytest.fixture
def new_user(new_visitor):
    """Call it with a name to get a browser that is logged in as a new user."""

    def sign_up(username):
        browser = new_visitor()
        body = {"username": username, "password": PASSWORD}
        assert browser.post("/api/signup", json=body).status_code == 200
        return browser

    return sign_up


@pytest.fixture
def client(new_user):
    return new_user("alice")
