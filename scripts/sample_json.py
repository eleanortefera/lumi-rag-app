"""Builds public/sample.json: the example book with questions and answers written by hand.

It lets visitors try Lumi without using the AI. Run again after changing the sample PDF:

    python -m scripts.sample_json
"""

import json
from dataclasses import asdict
from pathlib import Path

from lumi.reader import read_pdf


def choice(page: int, question: str, answer: str, wrong: list[str], why: str, quote: str) -> dict:
    # The right answer moves around, but the file stays the same every time it is built.
    options = list(wrong)
    options.insert(len(question) % 4, answer)
    return {
        "kind": "choice",
        "question": question,
        "options": options,
        "answer": answer,
        "why": why,
        "page": page,
        "quote": quote,
    }


def written(page: int, question: str, answer: str, why: str, quote: str) -> dict:
    return {
        "kind": "open",
        "question": question,
        "options": [],
        "answer": answer,
        "why": why,
        "page": page,
        "quote": quote,
    }


QUESTIONS = [
    choice(
        3,
        "After one week, who remembered more of the text?",
        "The group that had tested themselves",
        ["The group that read it four times", "Both groups remembered the same", "Neither group remembered anything"],
        "Trying to remember makes the path to an idea stronger. Reading again only makes it look familiar.",
        "the group that had tested themselves remembered about 61 percent, and the readers about 40 percent",
    ),
    choice(
        1,
        "When do we forget the fastest?",
        "Right after learning something",
        ["About one month later", "At the same speed all the time", "Only after the first week"],
        "The curve drops steeply at the start and then becomes almost flat.",
        "Forgetting is fastest right after learning, and then it slows down.",
    ),
    choice(
        4,
        "You have five hours to study. What works best?",
        "One hour on each of five days",
        ["Five hours in the last night", "Five hours on the first day", "It makes no difference"],
        "In the gaps you start to forget, and bringing the idea back is what makes it last.",
        "Five hours in one night and one hour on five days are the same amount of work. The second plan wins almost every time.",
    ),
    choice(
        2,
        "What is chunking?",
        "Grouping small pieces into one meaningful unit",
        ["Reading a text in small parts", "Doing two things at the same time", "Learning a list from the end"],
        "The desk stays small, but one bigger piece takes only one place on it.",
        "Grouping small pieces into one meaningful unit is called chunking.",
    ),
    written(
        5,
        "What does sleep do for the things you learned that day?",
        "The brain replays parts of the day and makes the new memories more stable.",
        "This is called consolidation.",
        "During sleep the brain replays parts of the day and makes new memories more stable.",
    ),
    choice(
        6,
        "Why does mixing different kinds of problems help?",
        "You learn to choose the right method",
        ["It feels easier than practising one kind", "You need less time for each problem", "You never make mistakes"],
        "When all problems are the same kind, the method is already chosen for you.",
        "Mixing teaches you to choose the method, not only to use it.",
    ),
    choice(
        2,
        "How many things can working memory hold, in newer research?",
        "About four",
        ["About seven", "About twenty", "There is no limit"],
        "Seven is the famous number from 1956. Later research found fewer.",
        "Later research by Nelson Cowan put the number closer to four.",
    ),
    choice(
        4,
        "You forgot an idea in a review. What comes next?",
        "Start again with a short gap",
        ["Wait longer before the next review", "Skip it and learn something new", "Read the whole book again"],
        "The gap grows when you remember, and becomes short again when you forget.",
        "Each time you forget it, start again with a short gap.",
    ),
    choice(
        5,
        "What is a good use of the hour before bed?",
        "A short review",
        ["A whole new chapter", "The hardest problems", "Studying until you can't any more"],
        "Sleep makes what you just reviewed more stable.",
        "So the hour before bed is a good time for a short review, and a bad time to start a whole new chapter.",
    ),
    written(
        3,
        "Why is a quiz also a way to learn, and not only a way to measure?",
        "Pulling an idea out of memory makes the path to it stronger.",
        "This is the testing effect.",
        "Pulling an idea out of memory makes the path to it stronger.",
    ),
]

ANSWERS = [
    {
        "question": "Why do I forget so fast?",
        "found": True,
        "answer": "Because the brain meets far more than it can use. It keeps what comes back and lets the rest go [1]. "
        "Most of it is lost right after learning, and then forgetting slows down [2].",
        "sources": [
            {"number": 1, "page": 1, "quote": "it keeps what comes back and lets the rest go"},
            {"number": 2, "page": 1, "quote": "Forgetting is fastest right after learning, and then it slows down."},
        ],
    },
    {
        "question": "Is reading again a good way to study?",
        "found": True,
        "answer": "Not really. It feels good because the text looks familiar, but recognising a page is not the same as "
        "remembering it [1]. In one study, students who tested themselves remembered about 61 percent after a week, and "
        "those who only read remembered about 40 percent [2].",
        "sources": [
            {
                "number": 1,
                "page": 3,
                "quote": "recognising a page is not the same as being able to remember it",
            },
            {
                "number": 2,
                "page": 3,
                "quote": "the group that had tested themselves remembered about 61 percent, and the readers about 40 percent",
            },
        ],
    },
    {
        "question": "My test is in one week. When should I review?",
        "found": True,
        "answer": "Leave a gap of one or two days between reviews [1]. Each time you remember something, wait a little "
        "longer. Each time you forget it, start again with a short gap [2].",
        "sources": [
            {"number": 1, "page": 4, "quote": "For a test in one week, a gap of one or two days worked well."},
            {"number": 2, "page": 4, "quote": "Each time you forget it, start again with a short gap."},
        ],
    },
]


def main() -> None:
    public = Path(__file__).parent.parent / "public"
    book = read_pdf((public / "sample.pdf").read_bytes())
    example = {"book": asdict(book), "questions": QUESTIONS, "answers": ANSWERS}
    (public / "sample.json").write_text(json.dumps(example, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
