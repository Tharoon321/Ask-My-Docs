"""Step 2 of ingestion: embed the chunks and store them in Qdrant.

Qdrant is the only place data is saved. Each point holds the vector plus the
original text, so the keyword index can always be rebuilt from it.
"""

from uuid import NAMESPACE_URL, uuid5

from google.genai import types
from qdrant_client import models

from app.config import COLLECTION, EMBEDDING_MODEL, EMBEDDING_SIZE, gemini, qdrant

BATCH_SIZE = 50


def embed(texts: list[str]) -> list[list[float]]:
    """Turn each text into a vector that captures its meaning."""
    vectors = []
    for i in range(0, len(texts), BATCH_SIZE):
        # One Content object per text: plain strings would be merged into one vector.
        contents = [
            types.Content(parts=[types.Part(text=text)])
            for text in texts[i : i + BATCH_SIZE]
        ]
        result = gemini.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=contents,
            config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_SIZE),
        )
        vectors += [item.values for item in result.embeddings]
    return vectors


def create_collection_if_missing() -> None:
    if qdrant.collection_exists(COLLECTION):
        return
    qdrant.create_collection(
        COLLECTION,
        vectors_config=models.VectorParams(
            size=EMBEDDING_SIZE, distance=models.Distance.COSINE
        ),
    )
    # Needed to filter by document name, which save_document does below.
    qdrant.create_payload_index(
        COLLECTION, "document", models.PayloadSchemaType.KEYWORD
    )


def save_document(name: str, chunks: list[str]) -> None:
    """Store a document. Uploading the same name again replaces the old version."""
    # Embed first: if the API call fails, the old version is still intact.
    vectors = embed([f"title: {name} | text: {chunk}" for chunk in chunks])

    create_collection_if_missing()
    same_document = models.Filter(
        must=[
            models.FieldCondition(key="document", match=models.MatchValue(value=name))
        ]
    )
    qdrant.delete(COLLECTION, points_selector=same_document, wait=True)
    qdrant.upsert(
        COLLECTION,
        points=[
            models.PointStruct(
                id=str(uuid5(NAMESPACE_URL, f"{name}#{i}")),
                vector=vector,
                payload={"document": name, "text": chunk},
            )
            for i, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
        ],
        wait=True,
    )


def vector_search(question: str, limit: int) -> list[dict]:
    """Find the chunks whose meaning is closest to the question."""
    if not qdrant.collection_exists(COLLECTION):
        return []
    [vector] = embed([f"task: search result | query: {question}"])
    result = qdrant.query_points(COLLECTION, query=vector, limit=limit)
    return [{"id": point.id, **point.payload} for point in result.points]


def load_all_chunks() -> list[dict]:
    if not qdrant.collection_exists(COLLECTION):
        return []
    chunks, offset = [], None
    while True:
        points, offset = qdrant.scroll(COLLECTION, limit=500, offset=offset)
        chunks += [{"id": point.id, **point.payload} for point in points]
        if offset is None:
            return chunks
