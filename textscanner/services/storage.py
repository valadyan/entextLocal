import csv
import json
import os

from ..core.models import SessionState


STATE_FILE = "state.json"


class SessionRepository:
    def __init__(self, path=STATE_FILE):
        self.path = path

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError, json.JSONDecodeError):
            data = {}
        return SessionState.from_dict(data)

    def save(self, state):
        temporary_path = self.path + ".tmp"
        with open(temporary_path, "w", encoding="utf-8") as file:
            json.dump(state.to_dict(), file, ensure_ascii=False, indent=2)
        os.replace(temporary_path, self.path)


class CsvVocabularyRepository:
    def read(self, path):
        counts = {}
        with open(path, "r", encoding="utf-8-sig", newline="") as file:
            for row in csv.reader(file):
                if not row or row[0].strip().lower() == "word":
                    continue
                word = row[0].strip().lower()
                if not word:
                    continue
                try:
                    count = max(0, int(row[1])) if len(row) > 1 and row[1].strip() else 0
                except ValueError:
                    count = 0
                counts[word] = max(counts.get(word, 0), count)
        return counts

    def write(self, path, words):
        with open(path, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["word"])
            for word in words:
                writer.writerow([word])


def normalize_state(state):
    return SessionState.from_dict(state).to_dict()


def make_session_state(
    geometry, text, counts, learned, current_tab, theme_name, scale, source_path,
    translation_dictionary, language="en", range_start=1, range_end=None,
    table_mode="words",
):
    return SessionState(
        geometry, text, dict(counts), set(learned), current_tab, table_mode,
        theme_name, scale, source_path, translation_dictionary, language,
        range_start, range_end,
    ).to_dict()


def load_state():
    return SessionRepository().load().to_dict()


def save_state(state):
    SessionRepository().save(SessionState.from_dict(state))


def read_word_table(path):
    return CsvVocabularyRepository().read(path)


def write_word_table(path, words):
    CsvVocabularyRepository().write(path, words)
