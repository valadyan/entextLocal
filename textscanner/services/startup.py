from dataclasses import dataclass

from ..core.grouping import LemmaResolver, WordFormGrouper
from ..core.library import WordLibrary
from ..core.models import TableMode
from .translations import DictionaryRepository, TranslationService


@dataclass
class BootstrapResult:
    state: object
    library: WordLibrary
    translator: TranslationService
    grouper: WordFormGrouper


class BootstrapService:
    def __init__(self, dictionary_repository=None):
        self.dictionary_repository = dictionary_repository or DictionaryRepository()

    def load(self, state, progress):
        progress("Preferences loaded", 10)
        progress("Discovering dictionaries", 20)
        resolver = LemmaResolver()
        translator = TranslationService(
            state.translation_dictionary,
            repository=self.dictionary_repository,
            resolver=resolver,
            load=False,
        )
        progress("Loading selected dictionary", 35, translator.dictionary_name)
        translator.load_selected()
        library = WordLibrary(state.counts, state.learned)
        progress("Preparing translations", 65, f"{len(library.counts)} words")
        translator.update(library.counts)
        grouper = WordFormGrouper(resolver)
        if state.table_mode == TableMode.GROUPED.value:
            progress("Grouping word forms", 80)
            grouper.prepare(library.counts, translator.source_language)
        progress("Building interface", 90)
        return BootstrapResult(state, library, translator, grouper)
