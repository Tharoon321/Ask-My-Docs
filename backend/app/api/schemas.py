"""The shape of every request and response. FastAPI rejects anything else (422)."""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

Username = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z0-9_]{3,30}$", to_lower=True)
]
# The upper limit stops someone from making the server hash a huge password.
Password = Annotated[str, Field(min_length=1, max_length=128)]


class Login(BaseModel):
    username: Username
    password: Password


class Signup(Login):
    code: str = Field(default="", max_length=100)


class Account(BaseModel):
    username: str


class SignupOptions(BaseModel):
    code_required: bool
    min_password_length: int


class Document(BaseModel):
    # No control characters, so a name can't break up the prompt or the log.
    name: str = Field(min_length=1, max_length=200, pattern=r"^[^\x00-\x1f\x7f]+$")
    text: str = Field(min_length=1, max_length=200_000)


class UploadResult(BaseModel):
    name: str
    chunks: int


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
