import pytest

from app.rag.chunking import split_into_chunks

WORDS = [f"word{i}" for i in range(1000)]


def test_chunks_respect_the_size_limit():
    chunks = split_into_chunks(" ".join(WORDS), chunk_size=100, overlap=10)
    assert all(len(chunk.split()) <= 100 for chunk in chunks)


def test_neighbouring_chunks_overlap():
    first, second, *_ = split_into_chunks(" ".join(WORDS), chunk_size=100, overlap=10)
    assert first.split()[-10:] == second.split()[:10]


def test_no_word_is_lost():
    chunks = split_into_chunks(" ".join(WORDS), chunk_size=100, overlap=10)
    assert {word for chunk in chunks for word in chunk.split()} == set(WORDS)


def test_original_formatting_is_kept():
    text = "# Refunds\n\nItems cost $5.00, not €5!"
    assert split_into_chunks(text) == [text]


def test_blank_text_gives_no_chunks():
    assert split_into_chunks("  \n ") == []


def test_overlap_must_be_smaller_than_chunk():
    with pytest.raises(ValueError):
        split_into_chunks("hello", chunk_size=10, overlap=10)
