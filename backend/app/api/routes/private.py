"""Endpoints for logged-in users.

The router itself requires a login, so an endpoint added here can't forget to.
"""

import time

from fastapi import APIRouter, Depends

from app.api.dependencies import CurrentUser, current_user
from app.api.schemas import Account, Answer, Document, Question, UploadResult
from app.services.documents import add_document, list_document_names, remove_document
from app.services.questions import answer_question

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])


@router.get("/me")
def me(user: CurrentUser) -> Account:
    return Account(username=user.username)


@router.get("/documents")
def list_documents(user: CurrentUser) -> list[str]:
    return list_document_names(user.id)


@router.post("/documents")
def upload_document(user: CurrentUser, document: Document) -> UploadResult:
    chunks = add_document(user.id, document.name, document.text)
    return UploadResult(name=document.name, chunks=chunks)


# ":path" because a document name may contain a slash.
@router.delete("/documents/{name:path}", status_code=204)
def delete_document(user: CurrentUser, name: str) -> None:
    remove_document(user.id, name)


@router.post("/ask")
def ask(user: CurrentUser, body: Question) -> Answer:
    start = time.perf_counter()
    answer, sources = answer_question(user.id, body.question)
    latency_ms = round((time.perf_counter() - start) * 1000)
    return Answer(answer=answer, sources=sources, latency_ms=latency_ms)
