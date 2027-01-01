"""Finds the passages that answer a question. BM25 ranking, written out so it can be read and tested."""

import math
from collections import Counter, defaultdict
from collections.abc import Sequence
from itertools import pairwise

from .reader import Passage
from .text import keywords

K1 = 1.4  # how fast repeating a word stops helping
B = 0.6  # how much long passages are held back
PAIR_BONUS = 0.35  # extra for two searched words standing next to each other


class Index:
    def __init__(self, passages: Sequence[Passage]) -> None:
        self.passages = list(passages)
        self._words = [keywords(passage.text) for passage in self.passages]
        self._average = sum(map(len, self._words)) / max(len(self._words), 1) or 1
        self._found_in: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for position, words in enumerate(self._words):
            for word, times in Counter(words).items():
                self._found_in[word].append((position, times))
        self._pairs = [set(pairwise(words)) for words in self._words]

    def _rarity(self, word: str) -> float:
        total, holding = len(self.passages), len(self._found_in.get(word, ()))
        return math.log(1 + (total - holding + 0.5) / (holding + 0.5))

    def search(self, question: str, extra_words: Sequence[str] = (), limit: int = 6) -> list[Passage]:
        """Best passages first. `extra_words` are synonyms: they help, but count for less."""
        asked = keywords(question)
        weights = {word: 0.4 for word in keywords(" ".join(extra_words))} | {word: 1.0 for word in asked}

        scores: dict[int, float] = defaultdict(float)
        for word, weight in weights.items():
            rarity = self._rarity(word)
            for position, times in self._found_in.get(word, ()):
                length = 1 - B + B * len(self._words[position]) / self._average
                scores[position] += weight * rarity * times * (K1 + 1) / (times + K1 * length)

        for pair in set(pairwise(asked)):
            bonus = PAIR_BONUS * (self._rarity(pair[0]) + self._rarity(pair[1]))
            for position in scores:
                if pair in self._pairs[position]:
                    scores[position] += bonus

        best = sorted(scores, key=lambda position: (-scores[position], position))[:limit]
        return [self.passages[position] for position in best]
