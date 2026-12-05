from .models import TableMode, VocabularyRow, VocabularyTab


class VocabularyTable:
    def __init__(self, library, translator, grouper):
        self.library = library
        self.translator = translator
        self.grouper = grouper

    def _counts(self, tab, scope=None):
        if tab == VocabularyTab.LEARNED.value:
            return {word: self.library.counts[word] for word in self.library.learned}
        if scope is not None:
            return {
                word: count for word, count in scope.items()
                if word in self.library.counts and word not in self.library.learned
            }
        return {
            word: count for word, count in self.library.counts.items()
            if word not in self.library.learned
        }

    def rows(self, tab=VocabularyTab.TO_LEARN.value, query="", sort="count", reverse=True,
             scope=None, mode=TableMode.WORDS.value):
        groups = self.grouper.groups(
            self._counts(tab, scope), self.translator.source_language, mode
        )
        query = query.strip().casefold()
        rows = []
        for group in groups:
            entry = self.translator.best_entry(group.representative, group.forms)
            summary = entry.summary
            if query and not any(query in word.casefold() for word in group.forms):
                if query not in group.representative.casefold() and query not in summary.casefold():
                    continue
            rows.append(VocabularyRow(
                key=group.key,
                word=group.representative,
                forms=group.forms,
                count=group.count,
                translation=summary,
                matched_word=entry.matched_word,
                definition=entry.definition,
                grouped=group.grouped,
            ))
        if sort == "word":
            return sorted(rows, key=lambda row: row.word, reverse=reverse)
        if sort == "translation":
            return sorted(
                rows, key=lambda row: (row.translation.casefold(), row.word), reverse=reverse
            )
        by_word = sorted(rows, key=lambda row: row.word)
        return sorted(by_word, key=lambda row: row.count, reverse=reverse)

    def size(self, tab, scope=None, mode=TableMode.WORDS.value):
        return len(self.grouper.groups(
            self._counts(tab, scope), self.translator.source_language, mode
        ))

    def totals(self, rows, tab, scope=None, mode=TableMode.WORDS.value):
        return {
            "visible_words": len(rows),
            "visible_occurrences": sum(row.count for row in rows),
            "translated": sum(bool(row.translation) for row in rows),
            "total_words": self.size(tab, scope, mode),
            "total_occurrences": sum(self.library.counts.values()),
            "learned_words": len(self.library.learned),
        }

    def tab_entries(self, tab):
        return self.library.tab_entries(tab)
