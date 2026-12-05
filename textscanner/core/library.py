from collections import Counter
from types import MappingProxyType

from .words import extract_words


class WordLibrary:
    def __init__(self, counts=None, learned=None):
        if not isinstance(counts, dict):
            counts = {}
        if not isinstance(learned, (list, set, tuple, frozenset)):
            learned = []
        self._counts = {}
        for word, count in counts.items():
            try:
                value = max(0, int(count))
            except (TypeError, ValueError):
                value = 1
            self._counts[str(word).lower()] = value
        self._learned = {
            str(word).lower() for word in learned if str(word).lower() in self._counts
        }

    @property
    def counts(self):
        return MappingProxyType(self._counts)

    @property
    def learned(self):
        return frozenset(self._learned)

    def replace_text(self, text):
        self.replace_counts(Counter(extract_words(text)), preserve_learned=True)
        return len(self._counts)

    def replace_counts(self, counts, preserve_learned=True):
        previous_learned = self._learned
        self._counts = {str(word).lower(): max(0, int(count)) for word, count in counts.items()}
        self._learned = previous_learned.intersection(self._counts) if preserve_learned else set()
        return len(self._counts)

    def merge_counts(self, counts, learned=False, keep_existing=False):
        for word, count in counts.items():
            word = str(word).strip().lower()
            if not word:
                continue
            if not (keep_existing and word in self._counts):
                self._counts[word] = max(self._counts.get(word, 0), count)
            if learned:
                self._learned.add(word)
            else:
                self._learned.discard(word)

    def mark_learned(self, words):
        self._learned.update(word for word in words if word in self._counts)

    def mark_unlearned(self, words):
        self._learned.difference_update(words)

    def remove(self, words):
        for word in words:
            self._counts.pop(word, None)
            self._learned.discard(word)

    def clear(self):
        self._counts.clear()
        self._learned.clear()

    def tab_entries(self, tab="all"):
        words = self._learned if tab == "learned" else self._counts.keys() - self._learned
        entries = ((word, self._counts[word]) for word in words)
        by_word = sorted(entries, key=lambda item: item[0])
        return sorted(by_word, key=lambda item: item[1], reverse=True)
