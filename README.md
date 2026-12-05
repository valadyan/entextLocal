# Text Scanner

Text Scanner is a local desktop application for building a frequency-sorted vocabulary from documents or pasted text. It helps you find word occurrences, review translations, track learned words, and import or export vocabulary tables.

The application runs entirely on your computer. It has no network service, telemetry, or database.

### Keyboard shortcuts

| Shortcut | Action |
| --- | --- |
| Ctrl+O | Open a document |
| Ctrl+S | Export CSV |
| Ctrl+N | New workspace |
| Ctrl+F | Focus the vocabulary filter |
| F5 | Rescan edited source text |
| Ctrl+A | Select all visible vocabulary rows |
| Delete | Remove selected words after confirmation |
| Return | Mark selected words learned or return them to the learning list |
| Escape | Clear the filter, otherwise clear selection |
| Ctrl++ / Ctrl+- | Zoom in or out |
| Ctrl+0 | Reset zoom |
| Ctrl+mouse wheel | Zoom where supported |


### Main features

- Extract words from text files, documents, ebooks, and pasted text.
- Edit source text and rescan it without losing learned status for words that remain.
- Sort and filter vocabulary by word, frequency, or translation.
- Use **Group forms** to combine inflected forms, sum their counts, and act on them together.
- Click a word to highlight its occurrences in the source text.
- Open complete dictionary entries for translated words.
- Click the speaker icon at the start of a row to hear the word pronounced aloud.
- Hovering a table row tints it with a distinct background color.
- Mark words as learned or return them to the learning list.
- Restrict the **To learn** list to a selected passage with the range slider beside the source text.
- Import and export CSV vocabulary tables.
- Switch between English and Russian interfaces with the **RU/EN** button.
- Use light and dark themes and adjustable interface zoom.

### Running the application

The application saves `state.json` in its current working directory when it closes normally. Launching from a read-only directory prevents session saving.

To run from source, use Python 3.10 or later:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

On Windows, use `.venv\Scripts\python` instead of `.venv/bin/python`.

### Basic workflow

1. Click **Open document**, or paste text into the source editor.
2. After editing the source, click **Rescan text** or press **F5**. Editing alone does not update word counts.
3. Use **To learn** and **Learned** to switch between vocabulary groups.
4. Type in the filter field to search both words and their loaded translations.
5. Click a word to highlight its source occurrences. Repeated clicks cycle through matches.
6. Click a translated cell to open its complete dictionary entry. The popup closes when you click outside it, press **Escape**, or use **Close**.
7. Select words and mark them learned, return them to the learning list, or remove them.
8. Toggle **Group forms** to switch between individual words and lemma groups. Grouped rows show the number of forms, navigate through every form's occurrences, and apply selection actions to the whole group. CSV export still contains the underlying individual words.

You can select multiple table rows with normal Ctrl/Shift selection or by pressing the left mouse button and dragging across rows. Dragging does not open translations or trigger source navigation.

### Dictionaries

The dictionary dropdown at the top controls translation lookup. It is separate from the **RU/EN** interface-language button.

Thirteen source-to-Russian dictionaries are bundled: Catalan, Czech, German, Greek, English, French, Italian, Japanese, Dutch, Polish, Spanish, Swedish, and Chinese.

Lookup first tries the exact headword and then dictionary-validated lemmas for supported languages. Japanese and Chinese use exact lookup only. Lemmatization is automatic but not perfect or context-sensitive.

### Text range slider

- The slider to the right of the source editor has two draggable handles: the top one marks the beginning of the text, the bottom one the end. Handles snap to whole lines.
- While a handle moves, the matching lines are selected in the source editor and the editor scrolls to show the handle's line.
- The **To learn** table is filtered when the handle is released: it then shows only words inside the selected lines, counted within them. The **To learn** tab count and the status line under the editor switch to the selected range (lines, characters) while a range is active. The **Learned** tab always shows the whole list.
- Double-click the slider to reset the full range. Opening a document or starting a new workspace also resets it.
- The range is kept across theme, zoom, and interface-language changes, and it is saved between app restarts.

### CSV import and export

- Export writes the words of the active tab, regardless of the current filter.
- CSV files use UTF-8 with a BOM and the header `word`.
- Import reads words and counts but ignores translation columns.
- Importing into **Learned** marks the words learned and keeps the counts already collected from the source text for words already in the vocabulary.
- Importing into **To learn** merges the words with the existing vocabulary, keeping the larger count for duplicate or existing words.
- Imported words receive the learned status associated with the active tab.

### Supported document formats

Plain text and several common source/document extensions work without additional packages. Unknown extensions are also tried as plain text.

PDF, DOCX, EPUB, RTF, HTML, and XHTML parsing is included through required dependencies installed from `requirements.txt`: `pypdf`, `python-docx`, `EbookLib`, `striprtf`, and `html2text`.

Notes:

- Scanned PDFs require external OCR before text extraction.
- LIT files must first be converted externally, for example with Calibre.
- Chinese and Japanese text needs spaces or another external segmentation step between words.


### Session data and privacy

The complete session is saved only during normal window close. It includes source text, word counts, learned words, interface settings, source path, selected dictionary, word/grouped table mode, and the selected source line range.

**The source text in `state.json` may be sensitive.** Do not share or commit that file unless you are comfortable sharing its contents. Both `state.json` and `state.json.tmp` are excluded from Git.

The Info button near the source editor contains an application overview, usage instructions, and shortcuts.

## For developers

### Project structure

- `main.py` — minimal development entry point.
- `textscanner/core/` — application-independent word extraction, session models, vocabulary counts, lemma grouping, filtering, sorting, and totals.
- `textscanner/services/` — document parsing, dictionary loading and lookup, session/CSV persistence, speech, and startup initialization.
- `textscanner/ui/app.py` — main-window composition, workflow coordination, events, shortcuts, themes, and zoom.
- `textscanner/ui/source_panel.py` — document controls, source editor, and source status.
- `textscanner/ui/vocabulary_panel.py` — vocabulary controls, table, and selection actions.
- `textscanner/ui/range_slider.py` — source-range drawing, dragging, and selection.
- `textscanner/ui/dialogs.py` — translation and application-information dialogs.
- `textscanner/ui/waiting_window.py` — modal progress display.
- `textscanner/ui/tasks.py` — worker threads and main-thread callback polling.
- `textscanner/ui/styles.py`, `theme.py`, and `windowing.py` — ttk styling, color palettes, and platform titlebar styling.
- `textscanner/localization.py` — English interface strings and Russian translations.
- `dicts/` — bundled dictionary index/data pairs and upstream notices.
- `main.spec` — persistent one-file, windowed PyInstaller configuration; modules are discovered through `main.py`.

The normal data flow is:

```text
document or edited source
    -> core.words.extract_words()
    -> WordLibrary
    -> VocabularyTable
    -> App and vocabulary Treeview
```

Keep `core/` independent of Tkinter and external services. Services may depend on core models but not on UI classes. Tkinter code belongs under `ui/`; panel and dialog classes own their widgets, while `App` coordinates workflows.

### Development setup

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Required dependencies are pinned in `requirements.txt`: LemmInflect, Simplemma, pypdf, python-docx, EbookLib, striprtf, html2text, and pyttsx3. NumPy, lxml, and typing-extensions are installed transitively. All document parsers are regular application imports and are included in packaged builds. pyttsx3 powers the table's speaker icons (pronunciation on click); it is imported defensively in `services/speech.py`, so the app still runs when it or a speech driver is missing.

Dictionary resources and the development session file are resolved relative to the process working directory. Run commands from the project root unless using a packaged `_MEIPASS` resource directory.

### Verification

There is no automated test suite or configured linter, formatter, type-checker, or CI. Do not assume those tools are available.

After Python changes, run:

```bash
.venv/bin/python -m py_compile main.py textscanner/*.py textscanner/core/*.py textscanner/services/*.py textscanner/ui/*.py
```

Exercise affected pure helpers directly without constructing `App`. Use temporary paths for storage checks and never overwrite the real `state.json` for testing.

A syntax check does not validate Tkinter behavior. With a real display, manually check affected workflows, including document scanning, source rescanning, filtering, sorting, drag and extended selection, occurrence navigation, translation popups, CSV round-trips, session restoration, dictionary switching, themes, interface languages, and zoom.

### PyInstaller build

Build from the project virtual environment using the checked-in spec:

```bash
.venv/bin/pyinstaller --clean --noconfirm main.spec
```

`main.spec` includes:

- Application modules discovered through `main.py`.
- All bundled `dicts` files.
- LemmInflect resource files.
- Simplemma `.plzma` language dictionaries.
- Required PDF, DOCX, EPUB, RTF, and HTML parser packages.
- NumPy through PyInstaller's existing hooks, including the `numpy.core.multiarray` compatibility import required by LemmInflect's pickled models.

The explicit LemmInflect and Simplemma data entries are required. Without them, packaged translation lookup can fail with missing files beneath the temporary `_MEI...` directory. The NumPy compatibility import is also required because PyInstaller does not discover modules referenced dynamically by those pickles.

Verify startup, translation lookup, and every document format on each target operating system; a Linux executable is not a Windows executable.

Launch packaged builds from a writable directory so the session can be saved.
