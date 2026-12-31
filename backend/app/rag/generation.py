"""Write the final answer from the retrieved chunks, using Gemini."""

from google.genai import types

from app.core.clients import gemini
from app.core.config import ANSWER_MODEL
from app.rag.citations import check_citations
from app.rag.prompts import INSTRUCTIONS, NO_ANSWER, build_prompt


def generate_answer(question: str, chunks: list[dict]) -> tuple[str, list[dict]]:
    if not chunks:
        return NO_ANSWER, []  # nothing retrieved, so don't let the model guess

    response = gemini.models.generate_content(
        model=ANSWER_MODEL,
        contents=build_prompt(question, chunks),
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCTIONS,
            temperature=0,
        ),
    )
    return check_citations(response.text or NO_ANSWER, chunks)
