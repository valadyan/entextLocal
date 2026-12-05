import queue
import threading
import tkinter as tk

from ..core.models import TaskProgress


class BackgroundTaskRunner:
    def __init__(self, root):
        self.root = root
        self._generation = 0

    def run(self, work, on_progress=None, on_success=None, on_error=None):
        self._generation += 1
        generation = self._generation
        events = queue.Queue()

        def progress(message, value=None, detail=""):
            if isinstance(message, TaskProgress):
                events.put(("progress", message))
            else:
                events.put(("progress", TaskProgress(message, value, detail)))

        def worker():
            try:
                result = work(progress)
            except Exception as error:
                events.put(("error", error))
            else:
                events.put(("success", result))

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

        def poll():
            if generation != self._generation:
                return
            try:
                while True:
                    kind, payload = events.get_nowait()
                    if kind == "progress":
                        if on_progress:
                            on_progress(payload)
                    elif kind == "success":
                        if on_success:
                            on_success(payload)
                        return
                    else:
                        if on_error:
                            on_error(payload)
                        return
            except queue.Empty:
                pass
            try:
                self.root.after(20, poll)
            except tk.TclError:
                pass

        poll()
        return thread

    def invalidate(self):
        self._generation += 1
