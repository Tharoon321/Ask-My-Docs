"""Connections to the outside services: Gemini and Cohere.

Each client is created once, when the server starts, and shared by all requests.
"not-set" lets the tests import this file without real keys.
"""

import cohere
from google import genai
from google.genai import types

from app.core import config

gemini = genai.Client(
    api_key=config.GEMINI_API_KEY or "not-set",
    http_options=types.HttpOptions(
        timeout=30_000,  # milliseconds
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
)

reranker = cohere.ClientV2(api_key=config.CO_API_KEY or "not-set", timeout=15)
