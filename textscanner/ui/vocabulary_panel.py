import base64
import tkinter as tk
from tkinter import ttk


_SPEAKER_ICONS = {
    "light": "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAVElEQVR4nGNgGBIgraD1Py45Jko0EzQgjYBmEGAhVyNMDQuxGsgOA1xg1oRqRooMgAEmhoEyIA05EGdB/YMuSQxgJMYWbJbAAF4v4NJEMqAknRAEAIpXHjhWHmZ5AAAAAElFTkSuQmCC",
    "dark": "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAVUlEQVR4nGNgGBJgxqLN/3HJMVGimaABMwhoBgEWcjXC1LAQq4HsMMAFMuJ8GSkyAAaYGAbKgBnIgZgB9Q+6JDGAkRhbsFkCA3i9gEsTyYCSdEIQAADMnCGkpTVWPAAAAABJRU5ErkJggg==",
}


class VocabularyPanel(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, style="Card.TFrame")
        self.app = app
        parent.add(self, minsize=app._px(430), stretch="always")

        controls = ttk.Frame(
            self, style="Card.TFrame", padding=(app._px(8), app._px(8), app._px(8), 0)
        )
        controls.pack(fill=tk.X)
        self.tab_buttons = {}
        for key, label in (("all", "To learn"), ("learned", "Learned")):
            button = ttk.Button(
                controls, text=app._tr(label), style="Tab.TButton",
                command=lambda tab=key: app.switch_tab(tab),
            )
            button.pack(side=tk.LEFT, padx=(0, app._px(4)))
            self.tab_buttons[key] = button

        self.mode_button = ttk.Button(
            controls, text=app._tr("Group forms"), command=app.toggle_table_mode
        )
        self.mode_button.pack(side=tk.LEFT, padx=(0, app._px(4)))
        app._update_mode_button(self.mode_button)

        self.search_entry = ttk.Entry(controls, textvariable=app.query_var)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(controls, text="x", width=2, command=app.clear_search).pack(
            side=tk.LEFT, padx=(app._px(4), app._px(6))
        )

        ttk.Button(
            controls, text=app._tr("Export table"), command=app.save_csv
        ).pack(side=tk.RIGHT)
        ttk.Button(
            controls, text=app._tr("Import table"), command=app.load_csv
        ).pack(side=tk.RIGHT, padx=(0, app._px(6)))

        ttk.Label(self, textvariable=app.stats_var, style="Muted.TLabel").pack(
            anchor="center", pady=(app._px(4), 0)
        )

        table_frame = ttk.Frame(
            self, style="Card.TFrame", padding=(app._px(8), 0, app._px(8), 0)
        )
        table_frame.pack(fill=tk.BOTH, expand=True)
        columns = ("word", "count", "translation", "actions")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="tree headings", selectmode="extended",
            height=5,
        )
        self.tree.column("#0", width=app._px(40), stretch=False, anchor="center")
        self.tree.heading("#0", text="")
        self.sound_icon = tk.PhotoImage(
            data=base64.b64decode(_SPEAKER_ICONS[app.theme_name])
        )
        self.columns = (
            ("word", 180, app._tr("Word"), "w"),
            ("count", 95, app._tr("Count"), "center"),
            ("translation", 240, app._tr("Translation"), "w"),
            ("actions", 125, app._tr("Action"), "center"),
        )
        for column, width, label, anchor in self.columns:
            self.tree.column(column, width=app._px(width), anchor=anchor, stretch=True)
            if column != "actions":
                self.tree.heading(column, text=label, command=lambda c=column: app.sort_by(c))
            else:
                self.tree.heading(column, text=label)
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.tag_configure("hover", background=app.palette["hover"])
        self.tree.tag_configure("odd", background=app.palette["zebra"])
        self.tree.tag_configure("even", background=app.palette["row"])
        self.tree.tag_configure("untranslated", foreground=app.palette["untranslated"])
        self.tree.tag_configure("action", foreground=app.palette["accent"])
        self.tree.bind("<<TreeviewSelect>>", app._on_tree_select)
        self.tree.bind("<ButtonPress-1>", app._on_tree_press)
        self.tree.bind("<ButtonRelease-1>", app._on_tree_release)
        self.tree.bind("<Motion>", app._on_tree_motion)
        self.tree.bind("<Leave>", app._on_tree_leave)
        self.tree.bind("<Delete>", lambda event: app.remove_selected())
        self.tree.bind("<Return>", lambda event: app.toggle_selected())
        self.tree.bind("<Control-a>", app._select_all)
        self.tree.bind("<Control-A>", app._select_all)

        selection_bar = ttk.Frame(
            self, style="Card.TFrame", padding=(app._px(10), app._px(6))
        )
        selection_bar.pack(fill=tk.X)
        actions = ttk.Frame(selection_bar, style="Card.TFrame")
        actions.pack(fill=tk.X)

        self.learn_button = ttk.Button(
            actions, text=app._tr("I know"), command=app.learn_selected
        )
        self.learn_button.pack(side=tk.LEFT)

        self.return_button = ttk.Button(
            actions, text=app._tr("Move back"), command=app.unlearn_selected
        )
        self.remove_button = ttk.Button(
            actions, text=app._tr("Remove"), style="Danger.TButton",
            command=app.remove_selected,
        )
        self.remove_button.pack(side=tk.RIGHT)
        self.clear_button = ttk.Button(
            actions, text=app._tr("Clear selection"), command=app.clear_selection
        )
        self.clear_button.pack(side=tk.RIGHT)
