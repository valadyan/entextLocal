import tkinter as tk


class RangeSlider(tk.Canvas):
    def __init__(self, parent, app):
        super().__init__(
            parent, width=app._px(16), bd=0, highlightthickness=0,
            bg=app.palette["card"],
        )
        self.app = app
        self._drag_handle = None
        self.bind("<Configure>", lambda event: self.draw())
        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Double-Button-1>", self._on_double_click)
        self.draw()

    def line_count(self):
        return int(self.app.text.index("end-1c").split(".")[0])

    def bounds(self):
        app = self.app
        total = self.line_count()
        start = min(max(1, app.range_start), total)
        end = total if app.range_end is None else min(max(app.range_end, start), total)
        return start, end

    def draw(self):
        app = self.app
        self.delete("all")
        height = self.winfo_height()
        width = self.winfo_width()
        if height < 4:
            return
        total = max(1, self.line_count())
        start, end = self.bounds()
        fractions = ((start - 1) / total, end / total)
        track_x = max(1, width // 2)
        self.create_line(
            track_x, 0, track_x, height, fill=app.palette["border"],
            width=max(1, app._px(2)),
        )
        if fractions[1] > fractions[0]:
            self.create_rectangle(
                max(0, track_x - app._px(3)), fractions[0] * height,
                min(width, track_x + app._px(3)), fractions[1] * height,
                fill=app.palette["accent_soft2"], outline="",
            )
        handle_h = app._px(8)
        for fraction in fractions:
            y = fraction * height
            self.create_rectangle(
                0, y - handle_h / 2, width - 1, y + handle_h / 2,
                fill=app.palette["accent"], outline=app.palette["border"],
            )

    def _line_at(self, y):
        height = max(1, self.winfo_height())
        fraction = min(1.0, max(0.0, y / height))
        total = max(1, self.line_count())
        return min(total, 1 + int(fraction * total))

    def _on_press(self, event):
        app = self.app
        app.text.focus_set()
        line = self._line_at(event.y)
        start, end = self.bounds()
        self._drag_handle = "start" if abs(line - start) <= abs(line - end) else "end"
        self._on_drag(event)

    def _on_drag(self, event):
        if self._drag_handle is None:
            return
        app = self.app
        total = max(1, self.line_count())
        start, end = self.bounds()
        line = self._line_at(event.y)
        if self._drag_handle == "start":
            app.range_start = max(1, min(line, end))
        else:
            app.range_end = None if line >= total else max(line, start)
        self.draw()
        self.show_selection(line)

    def _on_release(self, event=None):
        if self._drag_handle is None:
            return
        self._drag_handle = None
        self.app._refresh()
        self.app._update_source_stats()

    def _on_double_click(self, event=None):
        self.reset()
        self.app._update_source_stats()
        self.app._refresh()

    def reset(self):
        app = self.app
        app.range_start = 1
        app.range_end = None
        self.draw()
        app.text.tag_remove("sel", "1.0", "end")

    def show_selection(self, line=None):
        app = self.app
        app.text.tag_remove("sel", "1.0", "end")
        if app.range_start <= 1 and app.range_end is None:
            return
        start, end = self.bounds()
        app.text.tag_add("sel", f"{start}.0", f"{end}.end")
        app.text.see(f"{line if line is not None else start}.0")
