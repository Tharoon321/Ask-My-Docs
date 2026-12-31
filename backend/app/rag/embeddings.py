"""Turn text into vectors that capture its meaning, using Gemini."""

import time

from google.genai import types
from google.genai.errors import APIError

from app.core.clients import gemini
from app.core.config import EMBEDDING_MODEL, EMBEDDING_SIZE

BATCH_SIZE = 50

# Gemini's free tier embeds 100 texts a minute, and a long document has more chunks.
WAIT_SECONDS = 20
MAX_WAITS = 9  # 3 minutes in total


def embed(texts: list[str]) -> list[list[float]]:
    # One Content object per text: plain strings would be merged into one vector.
    contents = [types.Content(parts=[types.Part(text=text)]) for text in texts]
    result = gemini.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=contents,
        config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_SIZE),
    )
    return [item.values for item in result.embeddings]


def is_minute_limit(error: APIError) -> bool:
    # Waiting doesn't help when the limit for the whole day is used up.
    return error.code == 429 and "PerMinute" in str(error)


# Documents and questions get different prefixes, which tell the model which side
# of the search each text is on.
def embed_chunks(document: str, chunks: list[str]) -> list[list[float]]:
    texts = [f"title: {document} | text: {chunk}" for chunk in chunks]
    vectors = []
    waits = 0
    while len(vectors) < len(texts):
        try:
            vectors += embed(texts[len(vectors) : len(vectors) + BATCH_SIZE])
        except APIError as error:
            if waits == MAX_WAITS or not is_minute_limit(error):
                raise
            waits += 1
            time.sleep(WAIT_SECONDS)
    return vectors


def embed_question(question: str) -> list[float]:
    [vector] = embed([f"task: search result | query: {question}"])
    return vector
