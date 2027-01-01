"""The shapes of everything that goes in and out, checked before any work starts."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class PassageIn(BaseModel):
    id: int = Field(ge=0)
    page: int = Field(ge=1, le=1000)
    text: str = Field(min_length=1, max_length=1000)


Passages = Annotated[list[PassageIn], Field(min_length=1, max_length=1200)]


class BookOut(BaseModel):
    title: str
    pages: int
    passages: list[PassageIn]


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class AskIn(BaseModel):
    question: ShortText
    history: list[Message] = Field(default=[], max_length=6)
    passages: Passages


class Source(BaseModel):
    number: int
    page: int
    quote: str


class AskOut(BaseModel):
    found: bool
    answer: str
    sources: list[Source]


class QuizIn(BaseModel):
    passages: Passages
    already_asked: list[Annotated[str, StringConstraints(max_length=300)]] = Field(default=[], max_length=40)


class Question(BaseModel):
    kind: Literal["choice", "open"]
    question: str
    options: list[str]
    answer: str
    why: str
    page: int
    quote: str


class QuizOut(BaseModel):
    questions: list[Question]


class GradeIn(BaseModel):
    question: ShortText
    expected: ShortText
    quote: ShortText
    answer: ShortText


class GradeOut(BaseModel):
    verdict: Literal["right", "almost", "wrong"]
    feedback: str


class ReviewIn(BaseModel):
    step: int = Field(ge=0, le=20)
    was_right: bool


class ReviewOut(BaseModel):
    step: int
    due: datetime
