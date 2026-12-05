import csv
import os
import tkinter as tk
from collections import Counter
from datetime import datetime
from tkinter import filedialog, messagebox

from ..core.models import DocumentLoadResult, TableMode
from ..core.vocabulary import VocabularyTable
from ..core.words import WORD_CHAR_RE, extract_words
from ..localization import tr
from ..services.documents import FILE_TYPES, extract_text_from_file
from ..services.speech import speak
from ..services.startup import BootstrapService
from ..services.storage import (
    STATE_FILE,
    SessionRepository,
    make_session_state,
    read_word_table,
    save_state,
    write_word_table,
)
from .dialogs import AppInfoDialog, TranslationDialog
from .source_panel import SourcePanel
from .tasks import BackgroundTaskRunner
from .styles import configure_styles
from .theme import DARK, LIGHT
from .vocabulary_panel import VocabularyPanel
from .waiting_window import WaitingWindow
from .windowing import set_titlebar_color


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Text Scanner")
        self.minsize(960, 600)
        self._state = SessionRepository().load()
        self.language = self._state.language
        self.task_runner = BackgroundTaskRunner(self)
        self._startup_waiting = WaitingWindow(
            self,
            title=self._tr("Processing"),
            message=self._tr("Starting Text Scanner..."),
            determinate=True,
        )
        self.task_runner.run(
            lambda progress: BootstrapService().load(self._state, progress),
            on_progress=self._on_startup_progress,
            on_success=self._finish_startup,
            on_error=self._on_startup_error,
        )

    def _on_startup_progress(self, progress):
        message = self._tr(progress.message)
        if progress.detail:
            message += f" · {progress.detail}"
        self._startup_waiting.update_message(message)
        self._startup_waiting.update_progress(progress.value)

    def _finish_startup(self, result):
        self._state = result.state
        self.library = result.library
        self.translator = result.translator
        self.grouper = result.grouper
        self.vocabulary = VocabularyTable(self.library, self.translator, self.grouper)
        self.theme_name = self._state.theme_name
        self.palette = DARK if self.theme_name == "dark" else LIGHT
        self.scale = self._state.scale
        self.current_tab = self._state.current_tab
        self.table_mode = self._state.table_mode
        self.source_path = self._state.source_path
        self.selected = set()
        self.rows_data = []
        self.sort_column = "count"
        self.sort_reverse = True
        self.last_click_word = None
        self.last_occurrence = 0
        self._source_dirty = False
        self.range_start = self._state.range_start
        self.range_end = self._state.range_end
        self._hovered_row = None

        self.dictionary_var = tk.StringVar(
            value=self._dictionary_label(self.translator.dictionary_name)
        )
        self.query_var = tk.StringVar()
        self.stats_var = tk.StringVar()
        self.source_stats_var = tk.StringVar()
        self.document_var = tk.StringVar()
        self.selection_var = tk.StringVar(value=self._tr("No words selected"))
        self.status_var = tk.StringVar(
            value=self._tr("Open a document or paste text to begin.")
        )
        self.zoom_var = tk.StringVar()
        self.title(self._tr("Text Scanner"))

        self._setup_style()
        self._build_ui()
        self.query_var.trace_add("write", self._on_query_changed)
        self._bind_shortcuts()
        self._restore_state()
        self._refresh()
        self._startup_waiting.close()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._show_startup_warning, self.translator.error)

    def _on_startup_error(self, error):
        self._startup_waiting.close()
        messagebox.showerror(
            self._tr("Text Scanner"),
            self._tr("The application could not start:\n{error}", error=error),
            parent=self,
        )
        self.destroy()

    def _tr(self, text, **values):
        return tr(self.language, text, **values)

    def _dictionary_label(self, dictionary_name):
        label = next(
            (label for name, label in self.translator.dictionaries if name == dictionary_name),
            "",
        )
        source, separator, target = dictionary_name.partition("-")
        if separator and label:
            source_label, _, target_label = label.partition(" → ")
            return f"{self._tr(source_label)} → {self._tr(target_label)}"
        return label

    def _px(self, value):
        return max(1, int(round(value * self.scale)))

    def _setup_style(self):
        configure_styles(self)

    def _build_ui(self):
        self.paned = tk.PanedWindow(
            self, orient=tk.HORIZONTAL, bg=self.palette["bg"], sashwidth=self._px(5),
            sashrelief=tk.FLAT, bd=0, opaqueresize=True,
        )
        self.paned.pack(
            fill=tk.BOTH, expand=True, padx=self._px(12), pady=self._px(6)
        )
        self._build_source_panel()
        self._build_vocabulary_panel()

        self._update_theme_button()
        self._update_language_button()
        self._update_zoom_label()

    def _build_source_panel(self):
        self.source_panel = SourcePanel(self.paned, self)
        self.text = self.source_panel.text
        self.range_slider = self.source_panel.range_slider
        self.theme_button = self.source_panel.theme_button
        self.language_button = self.source_panel.language_button
        self.dictionary_combo = self.source_panel.dictionary_combo

    def _line_count(self):
        return self.range_slider.line_count()

    def _range_is_full(self):
        return self.range_start <= 1 and self.range_end is None

    def _range_line_bounds(self):
        return self.range_slider.bounds()

    def _draw_range_slider(self):
        self.range_slider.draw()

    def _reset_range(self):
        self.range_slider.reset()

    def _show_range_selection(self, line=None):
        self.range_slider.show_selection(line)

    def _range_counts(self):
        if self._range_is_full():
            return None
        start, end = self._range_line_bounds()
        return dict(Counter(extract_words(
            self.text.get(f"{start}.0", f"{end}.end")
        )))

    def _build_vocabulary_panel(self):
        self.vocabulary_panel = VocabularyPanel(self.paned, self)
        self.tab_buttons = self.vocabulary_panel.tab_buttons
        self.mode_button = self.vocabulary_panel.mode_button
        self.search_entry = self.vocabulary_panel.search_entry
        self.tree = self.vocabulary_panel.tree
        self._sound_icon = self.vocabulary_panel.sound_icon
        self._columns = self.vocabulary_panel.columns
        self.learn_button = self.vocabulary_panel.learn_button
        self.return_button = self.vocabulary_panel.return_button
        self.remove_button = self.vocabulary_panel.remove_button
        self.clear_button = self.vocabulary_panel.clear_button

    def _bind_shortcuts(self):
        self.bind_all("<Control-o>", lambda event: self.open_document())
        self.bind_all("<Control-O>", lambda event: self.open_document())
        self.bind_all("<Control-s>", lambda event: self.save_csv())
        self.bind_all("<Control-S>", lambda event: self.save_csv())
        self.bind_all("<Control-n>", lambda event: self.new_workspace())
        self.bind_all("<Control-N>", lambda event: self.new_workspace())
        self.bind_all("<Control-f>", self._focus_search)
        self.bind_all("<Control-F>", self._focus_search)
        self.bind_all("<F5>", lambda event: self.rescan_text())
        self.bind_all("<Escape>", self._on_escape)
        for sequence in ("<Control-plus>", "<Control-equal>", "<Control-KP_Add>"):
            self.bind_all(sequence, lambda event: self._zoom_by(1))
        for sequence in ("<Control-minus>", "<Control-KP_Subtract>"):
            self.bind_all(sequence, lambda event: self._zoom_by(-1))
        for sequence in ("<Control-0>", "<Control-KP_0>"):
            self.bind_all(sequence, lambda event: self._zoom_reset())
        self.bind_all("<Control-MouseWheel>", self._on_ctrl_wheel)
        self.bind_all("<Control-Button-4>", lambda event: self._zoom_by(1))
        self.bind_all("<Control-Button-5>", lambda event: self._zoom_by(-1))

    def _show_startup_warning(self, error):
        if error:
            messagebox.showwarning(
                self._tr("Translation dictionary"),
                self._tr(
                    "Failed to load \"{name}\":\n{error}\n\nTranslations will be empty.",
                    name=self.translator.dictionary_name, error=error,
                ),
                parent=self,
            )

    def _run_with_waiting(self, work, message, on_success, on_error=None,
                          title="Processing", determinate=False):
        waiting = WaitingWindow(
            self, title=self._tr(title), message=message, determinate=determinate
        )

        def update(progress):
            waiting.update_message(self._tr(progress.message))
            waiting.update_progress(progress.value)

        def succeed(result):
            waiting.close()
            on_success(result)

        def fail(error):
            waiting.close()
            if on_error:
                on_error(error)
            else:
                messagebox.showerror(
                    self._tr(title), str(error), parent=self
                )

        self.task_runner.run(work, update, succeed, fail)

    def _on_dictionary_changed(self, event=None):
        selected_label = self.dictionary_var.get()
        dictionary_name = next(
            (
                name for name, _label in self.translator.dictionaries
                if self._dictionary_label(name) == selected_label
            ),
            "",
        )
        if not dictionary_name or dictionary_name == self.translator.dictionary_name:
            return
        def work(progress):
            progress("Loading selected dictionary")
            return self.translator.switch(dictionary_name)

        def switched(error):
            if error:
                self.dictionary_var.set(
                    self._dictionary_label(self.translator.dictionary_name)
                )
                messagebox.showwarning(
                    self._tr("Translation dictionary"),
                    self._tr(
                        "Failed to load \"{name}\":\n{error}\n\nThe previous dictionary is still active.",
                        name=dictionary_name, error=error,
                    ),
                    parent=self,
                )
                return
            self.grouper.clear()
            self.selected.clear()
            self.last_click_word = None
            self._refresh()
            self.status_var.set(self._tr(
                "Using {dictionary}: {count} entries.",
                dictionary=self.dictionary_var.get(),
                count=len(self.translator.full_translations),
            ))

        self._run_with_waiting(
            work, self._tr("Loading selected dictionary"), switched,
            title="Translation dictionary",
        )

    def _restore_state(self):
        try:
            self.geometry(self._state.geometry)
        except tk.TclError:
            self.geometry("1280x760")
        self._set_text(self._state.text)
        if not self._range_is_full():
            self._draw_range_slider()
            self._show_range_selection()

    def _set_text(self, text):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        self.text.edit_reset()
        self.text.edit_modified(False)
        self._source_dirty = False
        self._update_source_stats()

    def _on_text_modified(self, event=None):
        if not self.text.edit_modified():
            return
        self._source_dirty = True
        self.text.edit_modified(False)
        self._update_source_stats()

    def _update_source_stats(self):
        content = self.text.get("1.0", "end-1c")
        lines = len(content.splitlines()) if content else 0
        suffix = self._tr(" · unsaved scan changes") if self._source_dirty else ""
        if self.source_path:
            name = os.path.basename(self.source_path)
        elif content:
            name = self._tr("Pasted or edited text")
        else:
            name = self._tr("No document loaded")
        self.document_var.set(name)
        if not self._range_is_full():
            start, end = self._range_line_bounds()
            self.source_stats_var.set(self._tr(
                "{name} · lines {start}-{end} of {total} · {characters} characters{suffix}",
                name=name, start=start, end=end, total=self._line_count(),
                characters=len(self.text.get(f"{start}.0", f"{end}.end")),
                suffix=suffix,
            ))
            return
        self.source_stats_var.set(self._tr(
            "{name} · {lines} lines · {characters} characters{suffix}",
            name=name, lines=lines, characters=len(content), suffix=suffix,
        ))

    def _refresh(self):
        self._hide_translation_hover()
        self._hovered_row = None
        self.translator.update(self.library.counts)
        self._update_tab_labels()
        self._update_sort_headings()
        self._update_mode_button()
        scope = self._range_counts()
        rows = self.vocabulary.rows(
            self.current_tab, self.query_var.get(), self.sort_column,
            self.sort_reverse, scope, self.table_mode,
        )
        visible_keys = {row.key for row in rows}
        self.selected.intersection_update(visible_keys)
        self.tree.delete(*self.tree.get_children())
        self.rows_data = rows
        selected_ids = []
        for index, row in enumerate(rows):
            word = f"{row.word} ({len(row.forms)})" if row.is_group else row.word
            action = self._tr(
                "Move back" if self.current_tab == "learned" else "I know"
            )
            tags = ["odd" if index % 2 else "even"]
            if not row.translation:
                tags.append("untranslated")
            item = self.tree.insert(
                "", "end", iid=f"row{index}", image=self._sound_icon,
                values=(word, row.count, row.translation or "—", action), tags=tuple(tags),
            )
            if row.key in self.selected:
                selected_ids.append(item)
        if selected_ids:
            self.tree.selection_set(selected_ids)
        self._update_stats()
        self._update_selection_ui()

    def _update_tab_labels(self):
        scope = self._range_counts()
        to_learn = self.vocabulary.size("all", scope, self.table_mode)
        learned = self.vocabulary.size("learned", mode=self.table_mode)
        labels = {
            "all": f"{self._tr('To learn')}  {to_learn}",
            "learned": f"{self._tr('Learned')}  {learned}",
        }
        for key, button in self.tab_buttons.items():
            button.configure(
                text=labels[key],
                style="TabActive.TButton" if key == self.current_tab else "Tab.TButton",
            )

    def _update_sort_headings(self):
        for column, _width, label, _anchor in self._columns:
            if column == "actions":
                continue
            suffix = ""
            if column == self.sort_column:
                suffix = "  ▼" if self.sort_reverse else "  ▲"
            self.tree.heading(column, text=label + suffix)

    def _update_stats(self):
        scope = self._range_counts()
        totals = self.vocabulary.totals(
            self.rows_data, self.current_tab, scope, self.table_mode
        )
        if not self.library.counts:
            self.stats_var.set(self._tr("Your word list is empty"))
            return
        text = self._tr(
            "{occurrences} occurrences · {translated} translated",
            occurrences=totals["visible_occurrences"], translated=totals["translated"],
        )
        if self.query_var.get().strip():
            text += self._tr(" · of {total} total", total=totals["total_words"])
        if scope is not None and self.current_tab == "all":
            text += self._tr(" · selection")
        self.stats_var.set(text)

    def _update_selection_ui(self):
        count = len(self.selected)
        self.selection_var.set(
            self._tr("No words selected") if not count
            else self._tr("{count} selected", count=count)
        )
        state = "normal" if count else "disabled"
        self.clear_button.configure(state=state)
        self.remove_button.configure(state=state)
        self.learn_button.configure(state=state if self.current_tab == "all" else "disabled")
        self.return_button.configure(state=state if self.current_tab == "learned" else "disabled")
        self.learn_button.pack_forget()
        self.return_button.pack_forget()
        target = self.learn_button if self.current_tab == "all" else self.return_button
        target.pack(side=tk.LEFT)

    def _on_query_changed(self, *args):
        if hasattr(self, "tree"):
            self.selected.clear()
            self._refresh()

    def _on_tree_select(self, event=None):
        self.selected = {
            self._row_data(item).key
            for item in self.tree.selection() if item.startswith("row")
        }
        if self._hovered_row and self._hovered_row in self.tree.selection():
            self._remove_row_hover(self._hovered_row)
            self._hovered_row = None
        self._update_selection_ui()

    def _on_tree_press(self, event):
        self._drag_start_item = None
        self._dragging = False
        region = self.tree.identify_region(event.x, event.y)
        item = self.tree.identify_row(event.y)
        if region == "tree" and item:
            speak(self._row_word(item))
            return "break"
        if region != "cell":
            return
        if item and self.tree.identify_column(event.x) == "#4":
            index = self.tree.index(item)
            row = self._row_data(item)
            if self.current_tab == "all":
                self.library.mark_learned(row.forms)
            else:
                self.library.mark_unlearned(row.forms)
            self.selected.discard(row.key)
            self._refresh()
            rows = self.tree.get_children()
            if index < len(rows):
                self._update_pointer_hover(rows[index], "#4")
            self.status_var.set(self._tr("Updated '{word}'.", word=row.word))
            return "break"
        if item:
            self._drag_start_item = item

    def _on_tree_drag(self, event):
        start_item = getattr(self, "_drag_start_item", None)
        item = self.tree.identify_row(event.y)
        if not start_item or not item:
            return
        rows = self.tree.get_children()
        start = self.tree.index(start_item)
        end = self.tree.index(item)
        first, last = sorted((start, end))
        self.tree.selection_set(rows[first:last + 1])
        self.tree.focus(item)
        self._dragging = True
        self._on_tree_select()
        return "break"

    def _on_tree_release(self, event):
        was_dragging = getattr(self, "_dragging", False)
        self._drag_start_item = None
        self._dragging = False
        if was_dragging:
            return "break"
        if event.state & 0x0005 or self.tree.identify_region(event.x, event.y) != "cell":
            return
        item = self.tree.identify_row(event.y)
        if not item or self.tree.identify_column(event.x) == "#4":
            return
        if self.tree.identify_column(event.x) == "#3":
            return self._on_translation_click(event)
        row = self._row_data(item)
        if row.key == self.last_click_word:
            self.last_occurrence += 1
        else:
            self.last_occurrence = 0
            self.last_click_word = row.key
        self._jump_to_words(row.forms, self.last_occurrence, row.word)

    def _on_translation_click(self, event):
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        if self.tree.identify_column(event.x) != "#3":
            return
        item = self.tree.identify_row(event.y)
        if not item:
            return
        row = self._row_data(item)
        if row.definition:
            self._show_translation(row.word, row.matched_word, row.definition, row.forms)
            return "break"

    def _show_translation(self, word, matched_word, definition, forms=()):
        return TranslationDialog(self, word, matched_word, definition, forms)

    def _show_app_info(self):
        return AppInfoDialog(self)

    def _on_tree_motion(self, event):
        if event.state & 0x0100:
            result = self._on_tree_drag(event)
            if result:
                return result
        self._update_pointer_hover(
            self.tree.identify_row(event.y), self.tree.identify_column(event.x)
        )

    def _update_pointer_hover(self, item, column):
        self._update_row_hover(item)
        is_clickable = bool(item) and column in ("#3", "#4")
        self.tree.configure(cursor="hand2" if is_clickable else "")
        hovered = (
            item if item and column == "#3"
            and self.tree.set(item, "translation") != "—" else None
        )
        self._update_translation_hover(hovered)

    def _on_tree_leave(self, event=None):
        self._update_row_hover(None)

    def _remove_row_hover(self, item):
        if not item or not self.tree.exists(item):
            return
        tags = list(self.tree.item(item, "tags"))
        if "hover" in tags:
            tags.remove("hover")
            self.tree.item(item, tags=tags)

    def _update_row_hover(self, item):
        if item == self._hovered_row:
            return
        self._remove_row_hover(self._hovered_row)
        self._hovered_row = item
        if item and item not in self.tree.selection():
            tags = list(self.tree.item(item, "tags"))
            if "hover" not in tags:
                tags.append("hover")
                self.tree.item(item, tags=tags)

    def _update_translation_hover(self, item):
        if not item:
            self._hide_translation_hover()
            return
        bounds = self.tree.bbox(item, "#3")
        if not bounds:
            self._hide_translation_hover()
            return
        label = getattr(self, "_translation_hover_label", None)
        if label is None or not label.winfo_exists():
            label = tk.Label(self.tree, padx=0, pady=0, anchor="w", cursor="hand2")
            self._translation_hover_label = label
            bindings = (
                ("<ButtonPress-1>", self._on_tree_press),
                ("<ButtonRelease-1>", self._on_tree_release),
                ("<B1-Motion>", self._on_tree_motion),
                ("<Motion>", self._on_tree_motion),
            )
            for sequence, handler in bindings:
                label.bind(
                    sequence,
                    lambda event, callback=handler:
                        self._forward_translation_hover_event(event, callback),
                )
        tags = self.tree.item(item, "tags")
        if item in self.tree.selection():
            background = self.palette["selection"]
        elif item == self._hovered_row:
            background = self.palette["hover"]
        else:
            background = self.palette["zebra"] if "odd" in tags else self.palette["row"]
        label.configure(
            text=self.tree.set(item, "translation"), background=background,
            foreground=self.palette["accent"],
            font=("Segoe UI", self._px(10), "underline"),
        )
        x, y, _width, height = bounds
        label.place(x=x + 4, y=y, height=height)
        self._hovered_translation = item

    def _hide_translation_hover(self):
        label = getattr(self, "_translation_hover_label", None)
        if label is not None:
            try:
                if label.winfo_exists():
                    label.place_forget()
                else:
                    self._translation_hover_label = None
            except tk.TclError:
                self._translation_hover_label = None
        self._hovered_translation = None

    def _forward_translation_hover_event(self, event, callback):
        label = self._translation_hover_label
        event.x += label.winfo_x()
        event.y += label.winfo_y()
        return callback(event)

    def _row_data(self, item):
        return self.rows_data[int(item[3:])]

    def _row_word(self, item):
        return self._row_data(item).word

    def _find_word_positions(self, word):
        positions = []
        count = tk.IntVar()
        start = "1.0"
        while True:
            position = self.text.search(word, start, stopindex="end", nocase=True, count=count)
            if not position or not count.get():
                break
            end = f"{position}+{count.get()}c"
            before = self.text.get(f"{position}-1c", position) if position != "1.0" else ""
            after = self.text.get(end, f"{end}+1c")
            if not WORD_CHAR_RE.match(before or " ") and not WORD_CHAR_RE.match(after or " "):
                positions.append((position, end))
            start = end
        return positions

    def _jump_to_words(self, words, occurrence=0, label=None):
        positions = sorted(
            (position for word in words for position in self._find_word_positions(word)),
            key=lambda position: tuple(map(int, position[0].split("."))),
        )
        label = label or next(iter(words), "")
        self.text.tag_remove("highlight", "1.0", "end")
        self.text.tag_remove("current", "1.0", "end")
        if not positions:
            self.status_var.set(self._tr(
                "'{word}' is not present in the current source text.", word=label
            ))
            return
        for start, end in positions:
            self.text.tag_add("highlight", start, end)
        start, end = positions[occurrence % len(positions)]
        self.text.tag_add("current", start, end)
        self.text.see(start)
        self.status_var.set(self._tr(
            "'{word}': occurrence {occurrence} of {total}",
            word=label, occurrence=occurrence % len(positions) + 1, total=len(positions),
        ))

    def _update_mode_button(self, button=None):
        button = button or getattr(self, "mode_button", None)
        if button is not None:
            button.configure(
                style="TabActive.TButton" if self.table_mode == TableMode.GROUPED.value
                else "Tab.TButton"
            )

    def toggle_table_mode(self):
        if self.table_mode == TableMode.GROUPED.value:
            self.table_mode = TableMode.WORDS.value
            self.selected.clear()
            self.last_click_word = None
            self._refresh()
            return
        counts = dict(self.library.counts)
        source_language = self.translator.source_language

        def work(progress):
            self.grouper.prepare(counts, source_language, progress)

        def ready(_result):
            self.table_mode = TableMode.GROUPED.value
            self.selected.clear()
            self.last_click_word = None
            self._refresh()

        self._run_with_waiting(
            work, self._tr("Grouping word forms"), ready,
            determinate=bool(counts),
        )

    def switch_tab(self, tab):
        self.current_tab = tab
        self.selected.clear()
        self.last_click_word = None
        self._refresh()

    def sort_by(self, column):
        if column == self.sort_column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = column
            self.sort_reverse = column == "count"
        self._refresh()

    def _selected_words(self):
        selected_rows = (row for row in self.rows_data if row.key in self.selected)
        return {word for row in selected_rows for word in row.forms}

    def learn_selected(self):
        words = self._selected_words()
        self.library.mark_learned(words)
        self.selected.clear()
        self._refresh()
        self.status_var.set(self._tr(
            "Marked {count} words as learned.", count=len(words)
        ))

    def unlearn_selected(self):
        words = self._selected_words()
        self.library.mark_unlearned(words)
        self.selected.clear()
        self._refresh()
        self.status_var.set(self._tr(
            "Moved {count} words back to the learning list.", count=len(words)
        ))

    def toggle_selected(self):
        if self.current_tab == "all":
            self.learn_selected()
        else:
            self.unlearn_selected()
        return "break"

    def remove_selected(self):
        words = self._selected_words()
        if not words:
            return "break"
        if not messagebox.askyesno(
            self._tr("Remove words"),
            self._tr("Remove {count} words from this workspace?", count=len(words)),
            parent=self,
        ):
            return "break"
        self.library.remove(words)
        self.selected.clear()
        self._refresh()
        self.status_var.set(self._tr("Removed {count} words.", count=len(words)))
        return "break"

    def clear_selection(self):
        self.tree.selection_remove(self.tree.selection())
        self.selected.clear()
        self._update_selection_ui()

    def _select_all(self, event=None):
        self.tree.selection_set(self.tree.get_children())
        return "break"

    def clear_search(self):
        self.query_var.set("")
        self.search_entry.focus_set()

    def _focus_search(self, event=None):
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")
        return "break"

    def _on_escape(self, event=None):
        if self.query_var.get():
            self.clear_search()
        else:
            self.clear_selection()
        return "break"

    def _confirm_discard(self):
        if not self.library.counts and not self.text.get("1.0", "end-1c").strip():
            return True
        return messagebox.askyesno(
            self._tr("Replace workspace"),
            self._tr(
                "Replace the current text and word counts? Your previous session is saved only when the app closes."
            ),
            parent=self,
        )

    def new_workspace(self):
        if not self._confirm_discard():
            return
        self.library.clear()
        self.source_path = ""
        self.selected.clear()
        self.query_var.set("")
        self._set_text("")
        self._reset_range()
        self._refresh()
        self.status_var.set(self._tr("New workspace ready."))
            
    def open_document(self):
        if not self._confirm_discard():
            return

        file_types = [(self._tr(label), patterns) for label, patterns in FILE_TYPES]
        path = filedialog.askopenfilename(parent=self, filetypes=file_types)
        if not path:
            return
        name = os.path.basename(path)

        def work(progress):
            progress(self._tr("Loading {name}...", name=name), 5)
            text = extract_text_from_file(path, self.language)
            if not text.strip():
                return DocumentLoadResult(path, text, {})
            progress(self._tr("Preparing dictionary"), 35)
            counts = dict(Counter(extract_words(text)))
            if not counts:
                return DocumentLoadResult(path, text, counts)
            progress(self._tr("Preparing translations"), 60)
            self.translator.update(counts)
            if self.table_mode == TableMode.GROUPED.value:
                self.grouper.prepare(
                    counts, self.translator.source_language,
                    lambda _message, value: progress("Grouping word forms", 60 + value * 0.35),
                )
            progress(self._tr("Building interface"), 100)
            return DocumentLoadResult(path, text, counts)

        def loaded(result):
            if not result.text.strip():
                messagebox.showwarning(
                    self._tr("Open document"),
                    self._tr(
                        "No text could be extracted from {name}.\n\nIf this is a scanned PDF, OCR is required first.",
                        name=name,
                    ),
                    parent=self,
                )
                return
            if not result.counts:
                messagebox.showwarning(
                    self._tr("Scan document"), self._tr("No words found in the text."), parent=self
                )
                return
            self.library.replace_counts(result.counts, preserve_learned=False)
            self.source_path = result.path
            self.current_tab = "all"
            self.selected.clear()
            self.query_var.set("")
            self._set_text(result.text)
            self._reset_range()
            self._refresh()
            self.status_var.set(self._tr(
                "Loaded {name}: {unique} unique words, {occurrences} occurrences.",
                name=name, unique=len(result.counts),
                occurrences=sum(self.library.counts.values()),
            ))

        def failed(error):
            if isinstance(error, (ValueError, OSError)):
                messagebox.showerror(self._tr("Open document"), str(error), parent=self)
            else:
                messagebox.showerror(
                    self._tr("Open document"),
                    self._tr("The document could not be parsed:\n{error}", error=error),
                    parent=self,
                )

        self._run_with_waiting(
            work, self._tr("Loading {name}...", name=name), loaded, failed,
            title="Open document", determinate=True,
        )

    def rescan_text(self):
        text = self.text.get("1.0", "end-1c")
        if not text.strip():
            messagebox.showinfo(
                self._tr("Rescan text"), self._tr("Paste or open some text first."), parent=self
            )
            return

        def work(progress):
            progress("Scanning text", 10)
            counts = dict(Counter(extract_words(text)))
            if counts:
                progress("Preparing translations", 35)
                self.translator.update(counts)
                if self.table_mode == TableMode.GROUPED.value:
                    self.grouper.prepare(
                        counts, self.translator.source_language,
                        lambda _message, value: progress("Grouping word forms", 35 + value * 0.6),
                    )
            progress("Building interface", 100)
            return counts

        def scanned(counts):
            if not counts:
                messagebox.showwarning(
                    self._tr("Rescan text"), self._tr("No words found in the text."), parent=self
                )
                return
            self.library.replace_counts(counts)
            self.selected.clear()
            self._source_dirty = False
            self.text.edit_modified(False)
            self._update_source_stats()
            self._refresh()
            self.status_var.set(self._tr(
                "Scan complete: {count} unique words.", count=len(counts)
            ))

        self._run_with_waiting(
            work, self._tr("Scanning text"), scanned,
            title="Rescan text", determinate=True,
        )

    def load_csv(self):
        file_types = [
            (self._tr("CSV files"), "*.csv"), (self._tr("All files"), "*.*")
        ]
        path = filedialog.askopenfilename(parent=self, filetypes=file_types)
        if not path:
            return
        try:
            counts = read_word_table(path)
        except (OSError, csv.Error) as error:
            messagebox.showerror(
                self._tr("Import CSV"),
                self._tr("Failed to load the CSV file:\n{error}", error=error),
                parent=self,
            )
            return
        learned = self.current_tab == "learned"
        self.library.merge_counts(counts, learned=learned, keep_existing=learned)
        self._refresh()
        self.status_var.set(self._tr(
            "Imported {count} words into the active tab.", count=len(counts)
        ))

    def save_csv(self):
        entries = self.library.tab_entries(self.current_tab)
        if not entries:
            messagebox.showinfo(
                self._tr("Export CSV"),
                self._tr("The active tab has no words to export."),
                parent=self,
            )
            return
        file_types = [
            (self._tr("CSV files"), "*.csv"), (self._tr("All files"), "*.*")
        ]
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv",
            initialfile=f"{self.current_tab}_{datetime.now().strftime('%Y-%m-%d-%H-%M-%S')}.csv",
            filetypes=file_types,
        )
        if not path:
            return
        try:
            write_word_table(path, [word for word, _ in entries])
        except OSError as error:
            messagebox.showerror(
                self._tr("Export CSV"),
                self._tr("Failed to save the file:\n{error}", error=error),
                parent=self,
            )
            return
        self.status_var.set(self._tr(
            "Exported {count} words to {path}.", count=len(entries), path=path
        ))

    def toggle_theme(self):
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self.palette = DARK if self.theme_name == "dark" else LIGHT
        self._rebuild_ui()

    def _update_theme_button(self):
        self.theme_button.configure(text=self._tr(
            "Use light theme" if self.theme_name == "dark" else "Use dark theme"
        ))

    def toggle_language(self):
        self.language = "ru" if self.language == "en" else "en"
        self.dictionary_var.set(
            self._dictionary_label(self.translator.dictionary_name)
        )
        self.status_var.set(self._tr("Open a document or paste text to begin."))
        self._rebuild_ui()

    def _update_language_button(self):
        self.language_button.configure(text="EN" if self.language == "ru" else "RU")

    def _rebuild_ui(self):
        geometry = self.geometry()
        content = self.text.get("1.0", "end-1c")
        yview = self.text.yview()
        dirty = self._source_dirty
        for child in list(self.winfo_children()):
            child.destroy()
        self.title(self._tr("Text Scanner"))
        self._setup_style()
        self._build_ui()
        self.geometry(geometry)
        self._set_text(content)
        self._source_dirty = dirty
        self._update_source_stats()
        self.text.yview_moveto(yview[0])
        self._show_range_selection()
        self._refresh()
        self.update_idletasks()
        set_titlebar_color(self, self.palette["card"], dark=self.theme_name == "dark")

    def _zoom_by(self, direction):
        self._set_scale(round(self.scale + direction * 0.1, 2))
        return "break"

    def _zoom_reset(self):
        self._set_scale(1.0)
        return "break"

    def _set_scale(self, value):
        value = max(0.5, min(3.0, value))
        if abs(value - self.scale) < 0.001:
            return
        self.scale = value
        self._rebuild_ui()

    def _update_zoom_label(self):
        self.zoom_var.set(self._tr("Zoom {percent}%", percent=round(self.scale * 100)))

    def _on_ctrl_wheel(self, event):
        return self._zoom_by(1 if event.delta > 0 else -1)

    def _save_state(self):
        state = make_session_state(
            geometry=self.geometry(),
            text=self.text.get("1.0", "end-1c"),
            counts=self.library.counts,
            learned=self.library.learned,
            current_tab=self.current_tab,
            table_mode=self.table_mode,
            theme_name=self.theme_name,
            scale=self.scale,
            source_path=self.source_path,
            translation_dictionary=self.translator.dictionary_name,
            language=self.language,
            range_start=self.range_start,
            range_end=self.range_end,
        )
        try:
            save_state(state)
        except OSError as error:
            messagebox.showwarning(
                self._tr("Session"),
                self._tr("Failed to save \"{path}\":\n{error}", path=STATE_FILE, error=error),
                parent=self,
            )

    def _on_close(self):
        self._save_state()
        self.destroy()
