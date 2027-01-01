import asyncio
import json

import httpx
import pytest

from lumi import coach
from lumi.llm import AIError, ask_json, shape
from lumi.reader import Passage

BOOK = [
    Passage(0, 1, "Forgetting is fastest right after learning, and then it slows down."),
    Passage(1, 2, "Pulling an idea out of memory makes the path to it stronger."),
]


def test_keeps_proven_sources_and_numbers_them_in_reading_order():
    reply = {
        "found": True,
        "answer": "Testing helps [3]. You forget fast [1, 2]. Made up [2].",
        "sources": [
            {"number": 1, "passage": 0, "quote": "Forgetting is fastest right after learning"},
            {"number": 2, "passage": 0, "quote": "Nobody ever forgets anything"},
            {"number": 3, "passage": 0, "quote": "Pulling an idea out of memory"},
        ],
    }
    result = coach.check_sources(reply, BOOK)
    assert result.answer == "Testing helps [1]. You forget fast [2]. Made up."
    assert [(source.number, source.page) for source in result.sources] == [(1, 2), (2, 1)]
    assert result.found


def test_an_answer_without_proof_is_not_found():
    reply = {"found": True, "answer": "Trust me.", "sources": []}
    assert not coach.check_sources(reply, BOOK).found


def question(**changes) -> dict:
    return {
        "kind": "choice",
        "question": "When is forgetting fastest?",
        "answer": "Right after learning",
        "wrong_options": ["After a week", "After a year", "Never"],
        "why": "The curve is steep at first.",
        "passage": 0,
        "quote": "Forgetting is fastest right after learning",
        **changes,
    }


@pytest.mark.parametrize(
    "broken",
    [
        {"quote": "This sentence is not in the book"},
        {"wrong_options": ["After a week", "After a week", "Never"]},
        {"wrong_options": ["right after learning.", "After a year", "Never"]},
        {"answer": " "},
    ],
)
def test_drops_bad_quiz_questions(broken: dict):
    questions = coach.check_quiz([question(**broken), question()], BOOK)
    assert len(questions) == 1
    assert questions[0].answer in questions[0].options
    assert questions[0].page == 1


def test_a_quiz_covers_the_whole_part():
    passages = [Passage(number, number + 1, "x" * 500) for number in range(100)]
    chosen = coach.spread(passages, 5000)
    assert len(chosen) == 10
    assert chosen[0].id == 0 and chosen[-1].id == 90


def test_looks_for_textbook_words_when_the_students_words_are_missing(monkeypatch):
    asked = []

    async def fake(system, messages, schema, **_):
        asked.append(messages[-1]["content"])
        if schema is coach.WORDS:
            return {"words": ["forgetting"]}
        quote = "Forgetting is fastest right after learning"
        return {"found": True, "answer": "At first [1].", "sources": [{"number": 1, "passage": 0, "quote": quote}]}

    monkeypatch.setattr(coach, "ask_json", fake)
    result = asyncio.run(coach.answer("vanish when?", [], BOOK))
    assert result.sources[0].page == 1
    assert "passage 0" in asked[1] and "passage 1" not in asked[1]


def run_ai(monkeypatch, groq: httpx.Response, google: httpx.Response | None = None):
    monkeypatch.setenv("GROQ_API_KEY", "a")
    monkeypatch.setenv("GEMINI_API_KEY", "b" if google else "")
    called = []

    def handle(request: httpx.Request) -> httpx.Response:
        called.append(request.url.host)
        return groq if "groq" in request.url.host else google

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            return await ask_json("s", [], shape(ok={"type": "boolean"}), client=client)

    return go, called


def says(text: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


@pytest.mark.parametrize("first", [httpx.Response(429), httpx.Response(500), says("{}"), says("not json")])
def test_the_second_ai_takes_over(monkeypatch, first):
    go, called = run_ai(monkeypatch, first, says(json.dumps({"ok": True})))
    assert asyncio.run(go()) == {"ok": True}
    assert called == ["api.groq.com", "generativelanguage.googleapis.com"]


@pytest.mark.parametrize(("first", "code"), [(httpx.Response(429), "busy"), (httpx.Response(401), "failed")])
def test_says_why_no_ai_answered(monkeypatch, first, code):
    go, _ = run_ai(monkeypatch, first)
    with pytest.raises(AIError) as error:
        asyncio.run(go())
    assert error.value.code == code
