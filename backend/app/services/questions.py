"""Answer a question: retrieve the right chunks, then generate from them."""

from app.core import config
from app.rag.generation import generate_answer
from app.rag.retrieval import find_relevant_chunks
from app.services.limits import count


def answer_question(owner: str, question: str) -> tuple[str, list[dict]]:
    """Return the answer and the sources it cites, using only the owner's documents."""
    for limit in config.ASK_PER_USER:
        count(f"ask:{owner}", limit)
    count("ask-total", config.ASK_TOTAL)
    return generate_answer(question, find_relevant_chunks(owner, question))
