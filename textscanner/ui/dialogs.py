import tkinter as tk
from tkinter import ttk

from .windowing import set_titlebar_color


class TextDialog(tk.Toplevel):
    def __init__(self, app, title, content, font_size=11, min_size=(360, 240),
                 initial_size=(640, 480)):
        super().__init__(app)
        self.app = app
        self.title(title)
        self.transient(app)
        self.configure(bg=app.palette["bg"])
        self.minsize(app._px(min_size[0]), app._px(min_size[1]))
        self.geometry(f"{app._px(initial_size[0])}x{app._px(initial_size[1])}")

        frame = ttk.Frame(self, padding=app._px(12))
        frame.pack(fill=tk.BOTH, expand=True)
        self.text = tk.Text(
            frame, wrap=tk.WORD, relief="flat", bd=0,
            padx=app._px(10), pady=app._px(10), font=("Segoe UI", app._px(font_size)),
            bg=app.palette["input"], fg=app.palette["text"],
            selectbackground=app.palette["accent_soft2"],
            selectforeground=app.palette["text"], spacing1=app._px(2),
            spacing3=app._px(2), highlightthickness=1,
            highlightbackground=app.palette["border"], highlightcolor=app.palette["accent"],
        )
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.text.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.text.insert("1.0", content)
        self.text.configure(state="disabled")

        footer = ttk.Frame(
            self, padding=(app._px(12), 0, app._px(12), app._px(12))
        )
        footer.pack(fill=tk.X)
        ttk.Button(footer, text=app._tr("Close"), command=self.destroy).pack(side=tk.RIGHT)
        self.bind("<Escape>", lambda event: self.destroy())
        self.text.focus_set()
        set_titlebar_color(self, app.palette["card"], dark=app.theme_name == "dark")
        self._center_over_parent()

    def _center_over_parent(self):
        app = self.app
        self.update_idletasks()
        width = max(150, self.winfo_reqwidth())
        height = max(100, self.winfo_reqheight())
        x = app.winfo_rootx() + (app.winfo_width() - width) // 2
        y = app.winfo_rooty() + (app.winfo_height() - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")


class TranslationDialog(TextDialog):
    def __init__(self, app, word, matched_word, definition, forms=()):
        if len(forms) > 1:
            definition = app._tr("Forms: {forms}", forms=", ".join(forms)) + "\n\n" + definition
        title = word if word == matched_word else f"{word} → {matched_word}"
        super().__init__(app, app._tr("Translation: {title}", title=title), definition)
        self.bind_all("<ButtonPress-1>", self._close_on_outside_click, add="+")
        self.bind("<Destroy>", self._remove_outside_binding)
        self.lift()
        self.focus_force()
        self.text.focus_set()

    def _close_on_outside_click(self, event):
        try:
            if not self.winfo_exists():
                return
            widget = event.widget
            while widget is not None:
                if widget == self:
                    return
                widget = getattr(widget, "master", None)
            self.destroy()
        except tk.TclError:
            pass

    def _remove_outside_binding(self, event):
        if event.widget == self:
            self.unbind_all("<ButtonPress-1>")


class AppInfoDialog(TextDialog):
    def __init__(self, app):
        sections = (
            ("About Text Scanner (https://github.com/valadyan/entextLocal)", "Text Scanner creates a frequency-sorted vocabulary from documents or pasted text. You can edit the source, track learned words, view translations, and import or export CSV tables."),
            ("How to use", "1. Open a document or paste text into the source editor.\n2. Press Rescan text or F5 after editing.\n3. Click a word to find its occurrences; click a translation for the full entry.\n4. Select words to mark them learned, return them to the learning list, or remove them.\n5. Use Group forms to combine inflected forms and their counts."),
            ("Shortcuts", "Ctrl+O — open document\nCtrl+S — export CSV\nCtrl+N — new workspace\nCtrl+F — filter words\nF5 — rescan text\nCtrl+A — select all visible words\nDelete — remove selected words\nEscape — clear filter or selection\nCtrl + / - / 0 — zoom in, out, or reset"),
        )
        content = "\n\n".join(
            f"{app._tr(heading)}\n{app._tr(body)}" for heading, body in sections
        )
        super().__init__(
            app, app._tr("Info"), content, font_size=10,
            min_size=(380, 320), initial_size=(560, 660),
        )
