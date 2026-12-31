"""Split a long document into small overlapping pieces."""

import re

from app.core.config import CHUNK_OVERLAP, CHUNK_SIZE


def split_into_chunks(
    text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[str]:
    """Slide a window of `chunk_size` words over the text.

    Neighbouring chunks share `overlap` words, so a sentence that falls on a
    boundary is still complete in at least one of them.
    """
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    # Remember where each word sits, so chunks keep the original formatting.
    words = list(re.finditer(r"\S+", text))
    chunks = []

    for start in range(0, len(words), chunk_size - overlap):
        window = words[start : start + chunk_size]
        chunks.append(text[window[0].start() : window[-1].end()])
        if start + chunk_size >= len(words):
            break  # this window reached the end; another would only repeat it

    return chunks
