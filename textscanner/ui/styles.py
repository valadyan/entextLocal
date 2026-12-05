import tkinter as tk
from tkinter import ttk


def configure_styles(app):
    style = ttk.Style(app)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    palette = app.palette
    app.configure(bg=palette["bg"])

    style.configure(
        ".", background=palette["bg"], foreground=palette["text"],
        font=("Segoe UI", app._px(10)), bordercolor=palette["border"],
    )
    style.configure("TFrame", background=palette["bg"])
    style.configure("Card.TFrame", background=palette["card"])
    style.configure("TLabel", background=palette["bg"], foreground=palette["text"])
    style.configure("Card.TLabel", background=palette["card"], foreground=palette["text"])
    style.configure(
        "Muted.TLabel", background=palette["card"], foreground=palette["muted"],
        font=("Segoe UI", app._px(9)),
    )
    style.configure(
        "Status.TLabel", background=palette["bg"], foreground=palette["muted"],
        font=("Segoe UI", app._px(9)),
    )
    style.configure(
        "Title.TLabel", background=palette["card"], foreground=palette["text"],
        font=("Segoe UI Semibold", app._px(16)),
    )
    style.configure(
        "Section.TLabel", background=palette["card"], foreground=palette["text"],
        font=("Segoe UI Semibold", app._px(11)),
    )
    style.configure(
        "TButton", padding=(app._px(9), app._px(5)), relief="flat",
        background=palette["heading"], foreground=palette["text"], borderwidth=1,
    )
    style.map(
        "TButton",
        background=[("active", palette["accent_soft"]), ("pressed", palette["accent_soft2"])],
        foreground=[("disabled", palette["muted"])],
        bordercolor=[("focus", palette["accent"]), ("!focus", palette["border"])],
    )
    style.configure(
        "Primary.TButton", background=palette["accent"], foreground="#ffffff",
        bordercolor=palette["accent"], font=("Segoe UI Semibold", app._px(10)),
    )
    style.map(
        "Primary.TButton",
        background=[("active", palette["accent_hover"]), ("pressed", palette["accent_hover"])],
        foreground=[("disabled", palette["muted"])],
    )
    style.configure(
        "Danger.TButton", background=palette["danger_bg"], foreground=palette["danger"],
    )
    style.map("Danger.TButton", background=[("active", palette["danger_hover"])])
    style.configure(
        "Tab.TButton", padding=(app._px(10), app._px(5)),
        background=palette["heading"], foreground=palette["muted"],
    )
    style.configure(
        "TabActive.TButton", padding=(app._px(10), app._px(5)),
        background=palette["accent_soft"], foreground=palette["accent"],
        font=("Segoe UI Semibold", app._px(10)),
    )
    style.configure(
        "TEntry", fieldbackground=palette["input"], foreground=palette["text"],
        bordercolor=palette["border"], lightcolor=palette["border"],
        darkcolor=palette["border"], padding=(app._px(7), app._px(5)),
    )
    style.map("TEntry", bordercolor=[("focus", palette["accent"])])
    style.configure(
        "TCombobox", fieldbackground=palette["input"], foreground=palette["text"],
        background=palette["heading"], arrowcolor=palette["muted"],
        bordercolor=palette["border"], lightcolor=palette["border"],
        darkcolor=palette["border"], padding=(app._px(7), app._px(5)),
    )
    style.map(
        "TCombobox", fieldbackground=[("readonly", palette["input"])],
        foreground=[("readonly", palette["text"])],
        bordercolor=[("focus", palette["accent"])],
    )
    style.configure(
        "Treeview", background=palette["card"], fieldbackground=palette["card"],
        foreground=palette["text"], rowheight=app._px(30), borderwidth=0,
        font=("Segoe UI", app._px(10)),
    )
    style.configure(
        "Treeview.Heading", background=palette["heading"], foreground=palette["muted"],
        relief="flat", font=("Segoe UI Semibold", app._px(9)),
        padding=(app._px(8), app._px(6)),
    )
    style.map(
        "Treeview",
        background=[("selected", palette["selection"])],
        foreground=[("selected", palette["text"])],
    )
    style.map("Treeview.Heading", background=[("active", palette["accent_soft"])])
    style.configure(
        "Vertical.TScrollbar", background=palette["scroll"], troughcolor=palette["card"],
        borderwidth=0, arrowsize=app._px(12),
    )
    style.map("Vertical.TScrollbar", background=[("active", palette["muted"])])
