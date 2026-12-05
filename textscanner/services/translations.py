import gzip
import os
import sys
import zlib

from ..core.grouping import LemmaResolver
from ..core.models import TranslationEntry, summarize_definition


DICTS_DIR = "dicts"
DEFAULT_DICTIONARY = "eng-rus"
DICT_BASE64_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
LANGUAGE_NAMES = {
    "cat": "Catalan", "ces": "Czech", "deu": "German", "ell": "Greek",
    "eng": "English", "fra": "French", "ita": "Italian", "jpn": "Japanese",
    "nld": "Dutch", "pol": "Polish", "rus": "Russian", "spa": "Spanish",
    "swe": "Swedish", "zho": "Chinese",
}


def resource_path(relative_path):
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


def _decode_dict_number(value):
    number = 0
    try:
        if not value:
            raise ValueError
        for character in value:
            number = number * 64 + DICT_BASE64_ALPHABET.index(character)
    except ValueError:
        raise ValueError(f"invalid base64 number {value!r}") from None
    return number


def short_translation(definition):
    return summarize_definition(definition)


class DictionaryRepository:
    def discover(self):
        dictionaries = []
        try:
            entries = os.scandir(resource_path(DICTS_DIR))
        except OSError:
            return []
        with entries:
            for entry in entries:
                if not entry.is_dir():
                    continue
                name = entry.name
                index_path = os.path.join(entry.path, name + ".index")
                data_path = os.path.join(entry.path, name + ".dict.dz")
                if not os.path.isfile(index_path) or not os.path.isfile(data_path):
                    continue
                source, separator, target = name.partition("-")
                if separator and source in LANGUAGE_NAMES and target in LANGUAGE_NAMES:
                    label = f"{LANGUAGE_NAMES[source]} → {LANGUAGE_NAMES[target]}"
                else:
                    label = name
                dictionaries.append((name, label))
        return sorted(dictionaries, key=lambda item: (item[0] != DEFAULT_DICTIONARY, item[1]))

    def load(self, dictionary_name=DEFAULT_DICTIONARY):
        if dictionary_name not in {name for name, _label in self.discover()}:
            return {}, f'Unknown dictionary "{dictionary_name}".'
        base_path = os.path.join(DICTS_DIR, dictionary_name, dictionary_name)
        try:
            return self._load(
                resource_path(base_path + ".index"),
                resource_path(base_path + ".dict.dz"),
            ), None
        except (OSError, ValueError, EOFError, zlib.error) as error:
            return {}, str(error)

    def _load(self, index_path, data_path):
        with gzip.open(data_path, "rb") as file:
            data = file.read()
        translations = {}
        with open(index_path, "r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, 1):
                try:
                    word, encoded_offset, encoded_size = line.rstrip("\r\n").split("\t")
                    offset = _decode_dict_number(encoded_offset)
                    size = _decode_dict_number(encoded_size)
                except ValueError as error:
                    raise ValueError(f"{index_path}: line {line_number}: {error}") from None
                end = offset + size
                if end > len(data):
                    raise ValueError(
                        f"{index_path}: line {line_number}: entry exceeds dictionary data"
                    )
                definition = data[offset:end].decode("utf-8").strip()
                word = word.lower()
                if word and definition:
                    previous = translations.get(word)
                    translations[word] = f"{previous}\n\n{definition}" if previous else definition
        return translations


class TranslationService:
    def __init__(self, dictionary_name=DEFAULT_DICTIONARY, repository=None, resolver=None,
                 load=True):
        self.repository = repository or DictionaryRepository()
        self.resolver = resolver or LemmaResolver()
        self.dictionaries = self.repository.discover()
        self.dictionary_labels = {label: name for name, label in self.dictionaries}
        dictionary_names = {name for name, _label in self.dictionaries}
        if not isinstance(dictionary_name, str) or dictionary_name not in dictionary_names:
            dictionary_name = (
                DEFAULT_DICTIONARY if DEFAULT_DICTIONARY in dictionary_names
                else self.dictionaries[0][0] if self.dictionaries else ""
            )
        self.dictionary_name = dictionary_name
        self.full_translations = {}
        self.translations = {}
        self._translation_cache = {}
        self.error = None
        if load:
            self.load_selected()

    @property
    def source_language(self):
        return self.dictionary_name.partition("-")[0]

    @property
    def dictionary_label(self):
        return next(
            (label for name, label in self.dictionaries if label and name == self.dictionary_name),
            "",
        )

    def name_for_label(self, label):
        return self.dictionary_labels.get(label)

    def load_selected(self):
        if self.dictionary_name:
            self.full_translations, self.error = self.repository.load(self.dictionary_name)
        else:
            self.full_translations = {}
            self.error = 'No valid dictionaries found in "dicts".'
        return self.error

    def switch(self, dictionary_name):
        translations, error = self.repository.load(dictionary_name)
        if error:
            return error
        self.dictionary_name = dictionary_name
        self.full_translations = translations
        self.translations = {}
        self._translation_cache.clear()
        self.error = None
        return None

    def lookup(self, word):
        word = word.lower()
        if word not in self._translation_cache:
            matched_word = None
            definition = ""
            if word in self.full_translations:
                matched_word = word
                definition = self.full_translations[word]
            else:
                for candidate in self.resolver.candidates(word, self.source_language):
                    if candidate in self.full_translations:
                        matched_word = candidate
                        definition = self.full_translations[candidate]
                        break
            self._translation_cache[word] = TranslationEntry(word, matched_word, definition)
        return self._translation_cache[word]

    def best_entry(self, representative, forms):
        entry = self.lookup(representative)
        if entry.definition:
            return entry
        for word in forms:
            entry = self.lookup(word)
            if entry.definition:
                return entry
        return self.lookup(representative)

    def entry(self, word):
        entry = self.lookup(word)
        return entry.matched_word, entry.definition or None

    def update(self, words):
        self.translations = {word: self.lookup(word).summary for word in words}
        return self.translations


TranslationManager = TranslationService


def available_dictionaries():
    return DictionaryRepository().discover()


def load_translations(dictionary_name=DEFAULT_DICTIONARY):
    return DictionaryRepository().load(dictionary_name)


def lemma_candidates(word, source_language="eng"):
    return LemmaResolver().candidates(word, source_language)


def lookup_translation(word, translations, source_language="eng"):
    word = word.lower()
    if word in translations:
        return word, translations[word]
    for candidate in LemmaResolver().candidates(word, source_language):
        if candidate in translations:
            return candidate, translations[candidate]
    return None, None
