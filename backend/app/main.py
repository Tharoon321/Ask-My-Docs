"""The web API. It also serves the built React app, so one server runs everything."""

import logging
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from google.genai.errors import APIError
from pydantic import BaseModel, Field

from app.chunking import split_into_chunks
from app.generation import generate_answer
from app.retrieval import find_relevant_chunks, reset_keyword_index
from app.store import load_all_chunks, save_document

logger = logging.getLogger(__name__)
app = FastAPI(title="Ask My Docs")


class Document(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1, max_length=200_000)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1_000)


class Source(BaseModel):
    number: int
    document: str
    text: str


class Answer(BaseModel):
    answer: str
    sources: list[Source]
    latency_ms: int


@app.exception_handler(APIError)
def handle_gemini_error(request: Request, error: APIError) -> JSONResponse:
    logger.error("Gemini call failed", exc_info=error)
    return JSONResponse(
        {"detail": "The AI service is busy. Try again in a minute."}, 503
    )


@app.exception_handler(Exception)
def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
    # Full details go to the server log; the user only sees a safe message.
    logger.error("Request to %s failed", request.url.path, exc_info=error)
    return JSONResponse({"detail": "Something went wrong. Please try again."}, 500)


# These are plain `def` (not `async def`) because the SDK calls block. FastAPI runs
# plain functions in a thread pool, so one slow request doesn't freeze the others.
@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/documents")
def list_documents() -> list[str]:
    return sorted({chunk["document"] for chunk in load_all_chunks()})


@app.post("/api/documents")
def upload_document(document: Document) -> dict:
    chunks = split_into_chunks(document.text)
    if not chunks:
        raise HTTPException(422, "The document is empty.")
    save_document(document.name, chunks)
    reset_keyword_index()
    return {"name": document.name, "chunks": len(chunks)}


@app.post("/api/ask")
def ask(body: Question) -> Answer:
    start = time.perf_counter()
    chunks = find_relevant_chunks(body.question)
    answer, sources = generate_answer(body.question, chunks)
    latency_ms = round((time.perf_counter() - start) * 1000)
    return Answer(answer=answer, sources=sources, latency_ms=latency_ms)


# Must come last: "/" matches every path the API routes above did not.
FRONTEND = Path(__file__).parents[2] / "frontend" / "dist"
if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True))
