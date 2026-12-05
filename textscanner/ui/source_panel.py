import tkinter as tk
from tkinter import ttk

from .range_slider import RangeSlider


class SourcePanel(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, style="Card.TFrame")
        self.app = app
        parent.add(self, minsize=app._px(300), stretch="always")

        heading = ttk.Frame(
            self, style="Card.TFrame", padding=(app._px(8), app._px(8), app._px(8), 0)
        )
        heading.pack(fill=tk.X)
        ttk.Button(
            heading, text=app._tr("Open document"), style="Primary.TButton",
            command=app.open_document,
        ).pack(side=tk.LEFT)
        ttk.Button(
            heading, text=app._tr("New workspace"), command=app.new_workspace
        ).pack(side=tk.LEFT, padx=(app._px(6), 0))

        self.theme_button = ttk.Button(heading, command=app.toggle_theme)
        self.theme_button.pack(side=tk.RIGHT)
        self.language_button = ttk.Button(
            heading, command=app.toggle_language, width=3
        )
        self.language_button.pack(side=tk.RIGHT, padx=(0, app._px(6)))

        self.dictionary_combo = ttk.Combobox(
            heading, textvariable=app.dictionary_var,
            values=[
                app._dictionary_label(name)
                for name, _label in app.translator.dictionaries
            ],
            state="readonly" if app.translator.dictionaries else "disabled",
        )
        self.dictionary_combo.pack(side=tk.RIGHT, expand=True)
        self.dictionary_combo.bind("<<ComboboxSelected>>", app._on_dictionary_changed)

        ttk.Label(self, textvariable=app.status_var, style="Muted.TLabel").pack(
            anchor="center", pady=(app._px(4), 0)
        )

        text_frame = ttk.Frame(
            self, style="Card.TFrame", padding=(app._px(8), 0, app._px(8), 0)
        )
        text_frame.pack(fill=tk.BOTH, expand=True)
        self.text = tk.Text(
            text_frame, wrap=tk.WORD, undo=True, relief="flat", bd=0,
            padx=app._px(8), pady=app._px(8), font=("Consolas", app._px(10)),
            bg=app.palette["input"], fg=app.palette["text"],
            insertbackground=app.palette["text"], selectbackground=app.palette["accent_soft2"],
            selectforeground=app.palette["text"], spacing1=app._px(1), spacing3=app._px(1),
            highlightthickness=1, highlightbackground=app.palette["border"],
            highlightcolor=app.palette["accent"],
        )
        scrollbar = ttk.Scrollbar(text_frame, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)
        self.text.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.range_slider = RangeSlider(text_frame, app)
        self.range_slider.grid(
            row=0, column=2, sticky="ns", padx=(app._px(6), app._px(2))
        )
        self.text.tag_configure("highlight", background=app.palette["highlight"])
        self.text.tag_configure("current", background=app.palette["current"])
        self.text.bind("<<Modified>>", app._on_text_modified)

        source_footer = ttk.Frame(
            self, style="Card.TFrame", padding=(app._px(10), app._px(6))
        )
        source_footer.pack(fill=tk.X)
        ttk.Label(
            source_footer, textvariable=app.source_stats_var, style="Muted.TLabel"
        ).pack(side=tk.LEFT)
        ttk.Button(
            source_footer, text=app._tr("Rescan text  (F5)"), command=app.rescan_text
        ).pack(side=tk.RIGHT)
        ttk.Button(
            source_footer, text=app._tr("Info"), command=app._show_app_info
        ).pack(side=tk.RIGHT, padx=(0, app._px(6)))
