import io
from itertools import pairwise
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from lumi.reader import PASSAGE_CHARS, Passage, ReadError, find_proof, pick_title, read_pdf, split_pages

SAMPLE = Path("public/sample.pdf").read_bytes()


def make_pdf(pages: list[list[str]]) -> bytes:
    file = io.BytesIO()
    page = canvas.Canvas(file)
    for lines in pages:
        for number, line in enumerate(lines):
            page.drawString(60, 780 - number * 16, line)
        page.showPage()
    page.save()
    return file.getvalue()


def test_reads_the_sample_book():
    book = read_pdf(SAMPLE, "sample.pdf")
    assert (book.title, book.pages) == ("How memory works", 6)
    assert {passage.page for passage in book.passages} == set(range(1, 7))
    assert all(len(passage.text) <= PASSAGE_CHARS for passage in book.passages)
    assert not any("How memory works 3" in passage.text for passage in book.passages), "footers are not study material"


def test_joins_words_cut_at_the_end_of_a_line():
    [passage] = split_pages(["Plants make sugar by photo-\nsynthesis in their leaves."])
    assert passage.text == "Plants make sugar by photosynthesis in their leaves."


def test_drops_headers_that_repeat_but_keeps_the_text():
    pages = [f"Biology, chapter 2\nFact number {word} stays.\n{number}" for number, word in enumerate("abcde", 1)]
    assert [passage.text for passage in split_pages(pages)] == [f"Fact number {word} stays." for word in "abcde"]


def test_long_pages_become_overlapping_passages():
    passages = split_pages([" ".join(f"Sentence number {number} says something new." for number in range(60))])
    assert len(passages) > 3
    for before, after in pairwise(passages):
        assert after.text.startswith(before.text.split(". ")[-1][:20])


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"hello", "not_pdf"),
        (b"%PDF-1.7 broken", "damaged"),
        (b"%PDF" + b"0" * 4_000_000, "too_big"),
        (make_pdf([[]]), "no_text"),
        (make_pdf([["x"]] * 151), "too_long"),
    ],
)
def test_says_what_is_wrong_with_a_file(data: bytes, code: str):
    with pytest.raises(ReadError) as error:
        read_pdf(data)
    assert error.value.code == code


def test_picks_a_useful_title():
    assert pick_title("Cell biology", "x.pdf") == "Cell biology"
    assert pick_title("Microsoft Word - final.docx", "cell_biology-week2.pdf") == "cell biology week2"
    assert pick_title("", "") == "My PDF"


def test_only_accepts_quotes_that_are_in_the_book():
    passages = [Passage(0, 1, "Sleep helps."), Passage(1, 2, "The “testing effect” makes the path\nstronger.")]
    assert find_proof('the "testing effect" makes the path stronger', passages) is passages[1]
    assert find_proof("the testing effect makes the path weaker", passages) is None
    assert find_proof("sleep", passages) is None, "one word proves nothing"
