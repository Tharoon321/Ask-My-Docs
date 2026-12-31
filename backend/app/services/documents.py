"""What a user can do with their documents: add, list and delete them."""

from app.core import config
from app.rag.chunking import split_into_chunks
from app.rag.keyword_search import reset_keyword_index
from app.rag.vector_store import delete_document, list_documents, save_document
from app.services.limits import count


class DocumentError(ValueError):
    """The message is safe to show to the user."""


def list_document_names(owner: str) -> list[str]:
    return list_documents(owner)


def add_document(owner: str, name: str, text: str) -> int:
    """Make a document searchable and return how many chunks it became."""
    if "\x00" in text:  # only in files like images; Postgres can't store it
        raise DocumentError("That isn't a text file.")
    chunks = split_into_chunks(text)
    if not chunks:
        raise DocumentError("The document is empty.")
    names = list_document_names(owner)
    if name not in names and len(names) >= config.MAX_DOCUMENTS_PER_USER:
        raise DocumentError(
            f"You can keep {config.MAX_DOCUMENTS_PER_USER} documents. "
            "Delete one to add another."
        )
    for limit in config.UPLOAD_PER_USER:
        count(f"upload:{owner}", limit)
    count("upload-total", config.UPLOAD_TOTAL)

    save_document(owner, name, chunks)
    reset_keyword_index(owner)
    return len(chunks)


def remove_document(owner: str, name: str) -> None:
    delete_document(owner, name)
    reset_keyword_index(owner)
