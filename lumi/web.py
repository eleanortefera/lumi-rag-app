"""The addresses the page calls. Nothing is stored here: the student's file stays in their browser."""

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from . import coach
from .limits import check_visitor
from .llm import AIError
from .models import (
    AskIn,
    AskOut,
    BookOut,
    GradeIn,
    GradeOut,
    PassageIn,
    QuizIn,
    QuizOut,
    ReviewIn,
    ReviewOut,
)
from .reader import MAX_BYTES, Passage, ReadError, read_pdf
from .schedule import next_review

app = FastAPI(title="Lumi", docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
limited = [Depends(check_visitor)]


@app.exception_handler(ReadError)
async def on_read_error(_: Request, error: ReadError) -> JSONResponse:
    return JSONResponse({"error": error.code}, 422)


@app.exception_handler(AIError)
async def on_ai_error(_: Request, error: AIError) -> JSONResponse:
    return JSONResponse({"error": error.code}, 503)


@app.exception_handler(HTTPException)
async def on_http_error(_: Request, error: HTTPException) -> JSONResponse:
    return JSONResponse({"error": str(error.detail)}, error.status_code)


@app.exception_handler(RequestValidationError)
async def on_bad_request(_: Request, __: RequestValidationError) -> JSONResponse:
    return JSONResponse({"error": "bad_request"}, 422)


def _passages(items: list[PassageIn]) -> list[Passage]:
    return [Passage(item.id, item.page, item.text) for item in items]


@app.post("/api/read", dependencies=limited)
async def read(file: UploadFile) -> BookOut:
    """Read a PDF and give back its text in short passages."""
    data = await file.read(MAX_BYTES + 1)
    book = await run_in_threadpool(read_pdf, data, file.filename or "")
    return BookOut(
        title=book.title,
        pages=book.pages,
        passages=[PassageIn(id=item.id, page=item.page, text=item.text) for item in book.passages],
    )


@app.post("/api/ask", dependencies=limited)
async def ask(body: AskIn) -> AskOut:
    """Answer a question from the book, with the sentences that prove it."""
    return await coach.answer(body.question, body.history, _passages(body.passages))


@app.post("/api/quiz", dependencies=limited)
async def quiz(body: QuizIn) -> QuizOut:
    """Make a short quiz from some pages."""
    questions = await coach.make_quiz(_passages(body.passages), body.already_asked)
    if not questions:
        raise AIError("failed")
    return QuizOut(questions=questions)


@app.post("/api/grade", dependencies=limited)
async def grade(body: GradeIn) -> GradeOut:
    """Mark an answer the student wrote in their own words."""
    return await coach.grade(body.question, body.expected, body.quote, body.answer)


@app.post("/api/review")
async def review(body: ReviewIn) -> ReviewOut:
    """Decide when to ask a question again."""
    step, due = next_review(body.step, body.was_right)
    return ReviewOut(step=step, due=due)
