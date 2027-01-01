import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lumi import limits
from lumi.reader import find_proof, read_pdf
from lumi.web import app

SAMPLE = Path("public/sample.pdf").read_bytes()
PASSAGE = {"id": 0, "page": 1, "text": "Sleep makes memories stable."}


@pytest.fixture
def page(monkeypatch) -> TestClient:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    limits._visits.clear()
    return TestClient(app, headers={"origin": "http://testserver"})


def test_reads_an_uploaded_pdf(page):
    answer = page.post("/api/read", files={"file": ("sample.pdf", SAMPLE)})
    assert answer.status_code == 200
    assert answer.json()["pages"] == 6


def test_explains_a_bad_file(page):
    answer = page.post("/api/read", files={"file": ("x.pdf", b"hello")})
    assert (answer.status_code, answer.json()) == (422, {"error": "not_pdf"})


def test_other_websites_are_refused(page):
    answer = page.post("/api/ask", json={}, headers={"origin": "https://example.com"})
    assert (answer.status_code, answer.json()) == (403, {"error": "not_allowed"})


def test_one_visitor_cannot_use_everything(page):
    codes = [page.post("/api/ask", json={}).status_code for _ in range(limits.PER_MINUTE + 1)]
    assert codes == [422] * limits.PER_MINUTE + [429]


def test_works_without_a_key_as_far_as_it_can(page):
    answer = page.post("/api/ask", json={"question": "Why sleep?", "passages": [PASSAGE]})
    assert (answer.status_code, answer.json()) == (503, {"error": "not_ready"})
    review = page.post("/api/review", json={"step": 0, "was_right": True}).json()
    assert review["step"] == 1


def test_the_ready_example_is_true():
    """Everything in the example that says "page 3" has to be on page 3."""
    example = json.loads(Path("public/sample.json").read_text())
    passages = read_pdf(SAMPLE).passages
    assert example["book"]["passages"] == [{"id": p.id, "page": p.page, "text": p.text} for p in passages]
    for item in [*example["questions"], *(source for qa in example["answers"] for source in qa["sources"])]:
        proof = find_proof(item["quote"], [p for p in passages if p.page == item["page"]])
        assert proof, item["quote"]
    for question in example["questions"]:
        assert question["kind"] == "open" or question["answer"] in question["options"]
