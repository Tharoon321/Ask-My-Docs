"""All settings and API clients live here, so the other files contain only RAG logic."""

import os

import cohere
from dotenv import load_dotenv
from google import genai
from google.genai import types
from qdrant_client import QdrantClient

load_dotenv()

EMBEDDING_MODEL = "gemini-embedding-2"
EMBEDDING_SIZE = 768
RERANK_MODEL = "rerank-v3.5"
ANSWER_MODEL = os.getenv("ANSWER_MODEL", "gemini-3.5-flash-lite")
COLLECTION = os.getenv("QDRANT_COLLECTION", "ask_my_docs_chunks")


def read_secret(name: str) -> str:
    # strip() because keys pasted into a hosting dashboard often carry a newline.
    return os.getenv(name, "").strip()


# Each client is created once, when the server starts, and shared by all requests.
# "not-set" lets the tests import this file without real keys.
gemini = genai.Client(
    api_key=read_secret("GEMINI_API_KEY") or "not-set",
    http_options=types.HttpOptions(
        timeout=30_000,  # milliseconds
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
)

reranker = cohere.ClientV2(api_key=read_secret("CO_API_KEY") or "not-set", timeout=15)

if read_secret("QDRANT_URL"):
    qdrant = QdrantClient(
        url=read_secret("QDRANT_URL"), api_key=read_secret("QDRANT_API_KEY"), timeout=30
    )
else:
    # No URL configured: run Qdrant inside this process. Data is lost on restart.
    qdrant = QdrantClient(":memory:")
