"""Turns a PDF into pages and short passages that can be searched and quoted."""

import io
import re
from collections import Counter
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from .text import squeeze

MAX_BYTES = 4_000_000
MAX_PAGES = 150
MAX_CHARS = 400_000
PASSAGE_CHARS = 600
OVERLAP_SENTENCES = 1

_SENTENCE_END = re.compile(r"(?<=[.!?؟።])\s+(?=[\"'“(\[]?[^\Wa-z_])")


class ReadError(Exception):
    """A PDF we can't use. `code` tells the page which sentence to show."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Passage:
    id: int
    page: int
    text: str


@dataclass(frozen=True)
class Book:
    title: str
    pages: int
    passages: list[Passage]


def read_pdf(data: bytes, filename: str = "") -> Book:
    if len(data) > MAX_BYTES:
        raise ReadError("too_big")
    if not data.startswith(b"%PDF"):
        raise ReadError("not_pdf")

    try:
        pdf = PdfReader(io.BytesIO(data))
        if pdf.is_encrypted and not pdf.decrypt(""):
            raise ReadError("locked")
        if len(pdf.pages) > MAX_PAGES:
            raise ReadError("too_long")
        pages = [page.extract_text() or "" for page in pdf.pages]
        title = str((pdf.metadata and pdf.metadata.title) or "")
    except ReadError:
        raise
    except (
        PyPdfError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        NotImplementedError,
    ) as error:
        raise ReadError("damaged") from error

    if sum(map(len, pages)) > MAX_CHARS:
        raise ReadError("too_long")

    passages = split_pages(pages)
    if sum(len(passage.text) for passage in passages) < 200:
        # A scan: pictures of text, without the text itself.
        raise ReadError("no_text")

    return Book(title=pick_title(title, filename), pages=len(pages), passages=passages)


def pick_title(title: str, filename: str) -> str:
    """Use the PDF's own title, unless it is empty or left over from the program that made it."""
    title = " ".join(title.split())
    if len(title) < 3 or re.search(r"\.(docx?|pptx?|indd|tex|pdf)$|^(microsoft|untitled|slide)\b", title, re.I):
        name = re.sub(r"\.pdf$", "", filename, flags=re.I)
        title = " ".join(re.sub(r"[_\-]+", " ", name).split())
    return (title or "My PDF")[:120]


def split_pages(pages: list[str]) -> list[Passage]:
    passages: list[Passage] = []
    for number, lines in enumerate(_without_repeats(pages), start=1):
        for text in _pack(_sentences(lines)):
            passages.append(Passage(id=len(passages), page=number, text=text))
    return passages


def _without_repeats(pages: list[str]) -> list[list[str]]:
    """Drop page numbers, and headers or footers that come back on most pages."""
    split = [[line.strip() for line in page.splitlines() if line.strip()] for page in pages]

    def key(line: str) -> str:
        return re.sub(r"\d+", "#", line.lower())

    edges = Counter(edge for lines in split for edge in {key(line) for line in lines[:2] + lines[-2:]})
    often = {edge for edge, times in edges.items() if len(pages) >= 4 and times > len(pages) * 0.5}

    return [
        [line for line in lines if key(line) not in often and not re.fullmatch(r"(page\s*)?\d{1,4}", line, re.I)]
        for lines in split
    ]


def _sentences(lines: list[str]) -> list[str]:
    text = ""
    for line in lines:
        # A word cut at the end of a line belongs together again.
        is_cut = text.endswith("-") and line[:1].islower()
        text = text[:-1] + line if is_cut else f"{text} {line}"
    return [part.strip() for part in _SENTENCE_END.split(" ".join(text.split())) if part.strip()]


def _pack(sentences: list[str]) -> list[str]:
    """Fill passages with whole sentences. Each one repeats the last sentence of the one before."""
    passages: list[str] = []
    current: list[str] = []
    for sentence in (piece for whole in sentences for piece in _cut(whole)):
        if current and len(" ".join([*current, sentence])) > PASSAGE_CHARS:
            passages.append(" ".join(current))
            kept = current[-OVERLAP_SENTENCES:]
            current = kept if len(" ".join([*kept, sentence])) <= PASSAGE_CHARS else []
        current.append(sentence)
    if current:
        passages.append(" ".join(current))
    return passages


def _cut(sentence: str) -> list[str]:
    """Tables and lists can come out as one endless sentence."""
    pieces = []
    while len(sentence) > PASSAGE_CHARS:
        at = sentence.rfind(" ", 0, PASSAGE_CHARS)
        at = at if at > 0 else PASSAGE_CHARS
        pieces.append(sentence[:at])
        sentence = sentence[at:].strip()
    return [*pieces, sentence] if sentence else pieces


def find_proof(quote: str, passages: list[Passage], first: int | None = None) -> Passage | None:
    """The passage that really contains this quote, or None when the AI made it up."""
    wanted = squeeze(quote)
    if len(wanted) < 12:
        return None
    ordered = sorted(passages, key=lambda passage: passage.id != first)
    return next((passage for passage in ordered if wanted in squeeze(passage.text)), None)
