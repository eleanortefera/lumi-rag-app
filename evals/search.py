"""Measures how often Lumi's search puts the right passage in front of the AI.

Uses SQuAD 1.1 (Stanford): 48 articles with questions written by people. Each article is treated as one book.
The paragraph a question was written for is the right answer, everything else in the article is not.

    python -m evals.search
"""

import json
import time
import urllib.request
from pathlib import Path

from lumi.reader import Passage
from lumi.search import Index

SOURCE = "https://raw.githubusercontent.com/rajpurkar/SQuAD-explorer/master/dataset/dev-v1.1.json"
FILE = Path(__file__).parent / "data" / "squad-dev-v1.1.json"
CUTS = (1, 3, 6)


def load() -> list[dict]:
    if not FILE.exists():
        FILE.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(SOURCE, FILE)
    return json.loads(FILE.read_text())["data"]


def measure(articles: list[dict]) -> dict[str, float]:
    hits = dict.fromkeys(CUTS, 0)
    asked = passages = 0
    started = time.perf_counter()
    for article in articles:
        texts = [paragraph["context"] for paragraph in article["paragraphs"]]
        index = Index([Passage(id=number, page=1, text=text) for number, text in enumerate(texts)])
        passages += len(texts)
        for right, paragraph in enumerate(article["paragraphs"]):
            for item in paragraph["qas"]:
                found = [passage.id for passage in index.search(item["question"], limit=max(CUTS))]
                asked += 1
                for cut in CUTS:
                    hits[cut] += right in found[:cut]
    seconds = time.perf_counter() - started
    return {
        "questions": asked,
        "passages per book": passages / len(articles),
        **{f"right passage in the first {cut}": hits[cut] / asked for cut in CUTS},
        "milliseconds per question": 1000 * seconds / asked,
    }


if __name__ == "__main__":
    for name, value in measure(load()).items():
        print(f"{name:32} {value:.1%}" if name.startswith("right") else f"{name:32} {value:,.1f}")
