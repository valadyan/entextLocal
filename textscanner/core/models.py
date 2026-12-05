import re
from dataclasses import dataclass, field
from enum import Enum


class VocabularyTab(str, Enum):
    TO_LEARN = "all"
    LEARNED = "learned"


class TableMode(str, Enum):
    WORDS = "words"
    GROUPED = "grouped"


class SortColumn(str, Enum):
    WORD = "word"
    COUNT = "count"
    TRANSLATION = "translation"


@dataclass
class SourceRange:
    start: int = 1
    end: int | None = None

    @property
    def is_full(self):
        return self.start <= 1 and self.end is None

    def bounds(self, total_lines):
        total_lines = max(1, total_lines)
        start = min(max(1, self.start), total_lines)
        end = total_lines if self.end is None else min(max(self.end, start), total_lines)
        return start, end

    def reset(self):
        self.start = 1
        self.end = None


@dataclass
class SourceDocument:
    text: str = ""
    path: str = ""
    dirty: bool = False

    @property
    def line_count(self):
        return len(self.text.split("\n")) if self.text else 1

    def lines_in_range(self, source_range):
        start, end = source_range.bounds(self.line_count)
        lines = self.text.split("\n")
        return "\n".join(lines[start - 1:end])


@dataclass
class Workspace:
    source: SourceDocument = field(default_factory=SourceDocument)
    source_range: SourceRange = field(default_factory=SourceRange)


@dataclass
class UserSettings:
    geometry: str = "1280x760"
    current_tab: str = VocabularyTab.TO_LEARN.value
    table_mode: str = TableMode.WORDS.value
    theme_name: str = "light"
    scale: float = 1.0
    translation_dictionary: str | None = None
    language: str = "en"


@dataclass
class SessionState:
    geometry: str = "1280x760"
    text: str = ""
    counts: dict = field(default_factory=dict)
    learned: set = field(default_factory=set)
    current_tab: str = VocabularyTab.TO_LEARN.value
    table_mode: str = TableMode.WORDS.value
    theme_name: str = "light"
    scale: float = 1.0
    source_path: str = ""
    translation_dictionary: str | None = None
    language: str = "en"
    range_start: int = 1
    range_end: int | None = None

    @classmethod
    def from_dict(cls, state):
        if not isinstance(state, dict):
            state = {}
        theme_name = state.get("theme", "light")
        if theme_name not in ("light", "dark"):
            theme_name = "light"
        try:
            scale = max(0.5, min(3.0, float(state.get("scale", 1.0))))
        except (TypeError, ValueError):
            scale = 1.0
        current_tab = state.get("current_tab", VocabularyTab.TO_LEARN.value)
        if current_tab not in {tab.value for tab in VocabularyTab}:
            current_tab = VocabularyTab.TO_LEARN.value
        table_mode = state.get("table_mode", TableMode.WORDS.value)
        if table_mode not in {mode.value for mode in TableMode}:
            table_mode = TableMode.WORDS.value
        language = state.get("language", "en")
        if language not in ("en", "ru"):
            language = "en"
        try:
            range_start = max(1, int(state.get("range_start", 1)))
        except (TypeError, ValueError):
            range_start = 1
        range_end = state.get("range_end")
        if range_end is not None:
            try:
                range_end = int(range_end)
            except (TypeError, ValueError):
                range_end = None
            else:
                if range_end < range_start:
                    range_end = None
        geometry = state.get("geometry", "")
        text = state.get("text", "")
        source_path = state.get("source_path", "")
        counts = state.get("dictionary", {})
        learned = state.get("learned", [])
        return cls(
            geometry=geometry if isinstance(geometry, str) and geometry else "1280x760",
            text=text if isinstance(text, str) else "",
            counts=counts if isinstance(counts, dict) else {},
            learned=set(learned) if isinstance(learned, (list, set, tuple)) else set(),
            current_tab=current_tab,
            table_mode=table_mode,
            theme_name=theme_name,
            scale=scale,
            source_path=source_path if isinstance(source_path, str) else "",
            translation_dictionary=state.get("translation_dictionary"),
            language=language,
            range_start=range_start,
            range_end=range_end,
        )

    @classmethod
    def from_runtime(cls, workspace, library, settings):
        return cls(
            geometry=settings.geometry,
            text=workspace.source.text,
            counts=dict(library.counts),
            learned=set(library.learned),
            current_tab=settings.current_tab,
            table_mode=settings.table_mode,
            theme_name=settings.theme_name,
            scale=settings.scale,
            source_path=workspace.source.path,
            translation_dictionary=settings.translation_dictionary,
            language=settings.language,
            range_start=workspace.source_range.start,
            range_end=workspace.source_range.end,
        )

    def to_dict(self):
        return {
            "geometry": self.geometry,
            "text": self.text,
            "dictionary": self.counts,
            "learned": sorted(self.learned),
            "current_tab": self.current_tab,
            "table_mode": self.table_mode,
            "theme": self.theme_name,
            "scale": self.scale,
            "source_path": self.source_path,
            "translation_dictionary": self.translation_dictionary,
            "language": self.language,
            "range_start": self.range_start,
            "range_end": self.range_end,
        }

    def runtime_settings(self):
        return UserSettings(
            geometry=self.geometry,
            current_tab=self.current_tab,
            table_mode=self.table_mode,
            theme_name=self.theme_name,
            scale=self.scale,
            translation_dictionary=self.translation_dictionary,
            language=self.language,
        )

    def runtime_workspace(self):
        return Workspace(
            SourceDocument(self.text, self.source_path),
            SourceRange(self.range_start, self.range_end),
        )


@dataclass(frozen=True)
class WordGroup:
    key: str
    representative: str
    forms: tuple
    count: int
    grouped: bool = False


@dataclass(frozen=True)
class VocabularyRow:
    key: str
    word: str
    forms: tuple
    count: int
    translation: str = ""
    matched_word: str | None = None
    definition: str = ""
    grouped: bool = False

    @property
    def is_group(self):
        return self.grouped and len(self.forms) > 1


def summarize_definition(definition):
    for line in definition.splitlines():
        line = re.sub(r"^\s*\d+\.\s*", "", line)
        line = re.split(r"[,;]", line, maxsplit=1)[0].strip()
        line = re.sub(r"^(?:\([^)]*\)\s*)+", "", line)
        match = re.match(r"[\u0400-\u04ff][\u0400-\u04ff\u0301'’-]*", line)
        if match:
            return match.group().replace("\u0301", "").strip("-'’")
    return ""


@dataclass(frozen=True)
class TranslationEntry:
    word: str
    matched_word: str | None = None
    definition: str = ""

    @property
    def summary(self):
        return summarize_definition(self.definition) if self.definition else ""


@dataclass(frozen=True)
class TaskProgress:
    message: str
    value: float | None = None
    detail: str = ""


@dataclass(frozen=True)
class DocumentLoadResult:
    path: str
    text: str
    counts: dict
