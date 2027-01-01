"""Small text helpers shared by search and proof checking."""

import re
import unicodedata

_WORD = re.compile(r"\w+", re.UNICODE)

STOP_WORDS = frozenset(
    "a about an and are as at be been but by can could did do does for from had has have how i if in into is it "
    "its me my of on or our should so than that the their them then there these they this those to us was we were "
    "what when where which who whom whose why will with would you your explain tell describe mean means".split()
)

_ENDINGS = (
    ("ational", "ate"),
    ("ization", "ize"),
    ("fulness", "ful"),
    ("iveness", "ive"),
    ("ements", "e"),
    ("ement", "e"),
    ("ingly", ""),
    ("ally", "al"),
    ("ies", "y"),
    ("ing", ""),
    ("ed", ""),
    ("es", ""),
    ("ly", ""),
    ("s", ""),
    ("e", ""),
)


def stem(word: str) -> str:
    """Cut common English endings, so that "testing" and "tests" meet. Short words stay whole."""
    for ending, replacement in _ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= 3 and not word.endswith("ss"):
            word = word[: -len(ending)] + replacement
            break
    # "planned" and "planning" become "plan"
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiouls":
        word = word[:-1]
    return word.removesuffix("e") if len(word) > 4 else word


def keywords(text: str) -> list[str]:
    """The words worth searching for, in order."""
    words = _WORD.findall(unicodedata.normalize("NFKC", text).lower())
    return [stem(word) for word in words if word not in STOP_WORDS]


def squeeze(text: str) -> str:
    """Only letters and digits. Two texts that look the same to a reader become equal."""
    return "".join(c for c in unicodedata.normalize("NFKC", text).lower() if c.isalnum())
