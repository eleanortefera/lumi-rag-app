from datetime import UTC, datetime, timedelta

from lumi.reader import Passage
from lumi.schedule import STEPS, next_review
from lumi.search import Index
from lumi.text import keywords, stem

BOOK = [
    Passage(0, 1, "Working memory is like a small desk with little room."),
    Passage(1, 2, "Students who tested themselves remembered more after one week."),
    Passage(2, 3, "Deep sleep makes new memories stable."),
]


def test_finds_other_forms_of_a_word():
    assert Index(BOOK).search("Why does testing help students?")[0].id == 1


def test_extra_words_help_but_count_for_less():
    index = Index(BOOK)
    assert index.search("nap", ["sleep"])[0].id == 2
    assert index.search("desk", ["sleep"])[0].id == 0


def test_returns_nothing_when_nothing_matches():
    assert Index(BOOK).search("volcano") == []
    assert Index([]).search("volcano") == []


def test_word_endings():
    assert stem("planned") == stem("planning") == stem("plans") == "plan"
    assert stem("studies") == stem("study")
    assert keywords("What is the forgetting curve?") == keywords("Forgetting curves")


def test_works_in_arabic_and_amharic():
    book = [Passage(0, 1, "النوم يثبت الذاكرة"), Passage(1, 2, "እንቅልፍ ትውስታን ያጠናክራል")]
    assert Index(book).search("النوم")[0].id == 0
    assert Index(book).search("እንቅልፍ")[0].id == 1


def test_right_answers_wait_longer_and_wrong_ones_start_again():
    now = datetime(2027, 1, 1, tzinfo=UTC)
    step, gaps = 0, []
    for _ in range(7):
        step, due = next_review(step, True, now)
        gaps.append(due - now)
    assert gaps == [*STEPS[1:], STEPS[-1], STEPS[-1]]
    assert next_review(step, False, now) == (0, now + timedelta(minutes=10))
