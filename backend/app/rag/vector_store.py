"""Save chunks to the database and search them by meaning.

This is the only place document text is saved. Each row holds the vector, the original
text and its owner. Every function here takes the owner and filters by it, which is
what keeps one user's documents invisible to another.
"""

from sqlalchemy import delete, func, literal, select

from app.core.database import Chunk, Database, User
from app.rag.embeddings import embed_chunks, embed_question

# What the rest of the pipeline needs. The vector is large, so it stays behind.
COLUMNS = (Chunk.id, Chunk.document, Chunk.text)


def save_document(owner: str, name: str, chunks: list[str]) -> None:
    """Store a document. Uploading the same name again replaces the old version."""
    # Embed first, so the database isn't kept waiting for a slow API call.
    vectors = embed_chunks(name, chunks)
    rows = [
        Chunk(owner=owner, document=name, text=chunk, embedding=vector)
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]
    # One transaction: if any step fails, the old version is still there.
    with Database.begin() as db:
        # Makes a second upload by the same user wait, so versions can't get mixed.
        db.execute(select(User.id).where(User.id == owner).with_for_update())
        db.execute(delete(Chunk).where(Chunk.owner == owner, Chunk.document == name))
        db.add_all(rows)


def delete_document(owner: str, name: str) -> None:
    with Database.begin() as db:
        db.execute(delete(Chunk).where(Chunk.owner == owner, Chunk.document == name))


def list_documents(owner: str) -> list[str]:
    with Database() as db:
        names = db.scalars(
            select(Chunk.document).where(Chunk.owner == owner).distinct()
        )
        return sorted(names)


def vector_search(owner: str, question: str, limit: int) -> list[dict]:
    """Find the owner's chunks whose meaning is closest to the question.

    This compares the question with every chunk the owner has. That finds the true
    best matches, and is quick because each user can only keep a few documents.
    """
    if not list_documents(owner):
        return []  # nothing to search, so don't spend an API call on the question
    vector = literal(embed_question(question), Chunk.embedding.type)
    distance = func.cosine_distance(Chunk.embedding, vector)
    query = select(*COLUMNS).where(Chunk.owner == owner).order_by(distance).limit(limit)
    with Database() as db:
        return [dict(row) for row in db.execute(query).mappings()]


def load_chunks(owner: str) -> list[dict]:
    query = select(*COLUMNS).where(Chunk.owner == owner).order_by(Chunk.id)
    with Database() as db:
        return [dict(row) for row in db.execute(query).mappings()]
