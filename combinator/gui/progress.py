"""Modal progress dialog for long-running generation."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from ..core import Spec, format_count
from ..i18n import _
from ..output import CancelledError, write_spec_to_file
from .common import center_on_parent


class ProgressDialog(tk.Toplevel):
    """Write a spec to a file in a worker thread, with progress and cancel."""

    def __init__(self, master: tk.Misc, spec: Spec, target: Path) -> None:
        super().__init__(master)
        self.title(_("Generating"))
        self.transient(master)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self._request_cancel)

        self._spec = spec
        self._target = target
        self._cancel = threading.Event()
        self._events: queue.Queue[tuple[str, object]] = queue.Queue()
        self._total = spec.solution_count()
        self.succeeded = False
        self.cancelled = False
        self.error: Exception | None = None

        self._build_widgets()
        self._update_message(0)
        center_on_parent(self, master)
        self.grab_set()
        self.after(50, self._start)
        self.after(100, self._poll)

    def _build_widgets(self) -> None:
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=_("Writing the output file…")).pack(anchor="w")
        self._message_label = ttk.Label(frame)
        self._message_label.pack(anchor="w", pady=(4, 6))
        self._bar = ttk.Progressbar(
            frame,
            mode="determinate",
            maximum=max(self._total, 1),
            length=320,
        )
        self._bar.pack(fill="x")
        self._cancel_button = ttk.Button(
            frame, text=_("Cancel"), command=self._request_cancel
        )
        self._cancel_button.pack(anchor="e", pady=(8, 0))

    def _update_message(self, written: int) -> None:
        self._message_label.configure(
            text=_("Writing {written} of {total} solutions…").format(
                written=format_count(written), total=format_count(self._total)
            )
        )

    def _start(self) -> None:
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        try:
            write_spec_to_file(
                self._spec,
                self._target,
                progress=lambda n: self._events.put(("progress", n)),
                cancel=self._cancel,
                # A few hundred updates at most, even for huge outputs.
                chunk_size=max(1000, self._total // 200),
            )
        except CancelledError:
            self._events.put(("cancelled", None))
        except Exception as exc:  # reported in the main thread
            self._events.put(("error", exc))
        else:
            self._events.put(("done", None))

    def _request_cancel(self) -> None:
        self._cancel.set()
        self._cancel_button.configure(state="disabled")
        self._message_label.configure(text=_("Cancelling…"))

    def _poll(self) -> None:
        latest_progress: int | None = None
        terminal: tuple[str, object] | None = None

        while True:
            try:
                kind, value = self._events.get_nowait()
            except queue.Empty:
                break
            if kind == "progress":
                latest_progress = int(value)
            else:
                terminal = (kind, value)

        if latest_progress is not None:
            self._bar["value"] = latest_progress
            self._update_message(latest_progress)

        if terminal is not None:
            kind, value = terminal
            if kind == "done":
                self.succeeded = True
            elif kind == "cancelled":
                self.cancelled = True
            else:
                self.error = value
            self._close()
            return

        self.after(100, self._poll)

    def _close(self) -> None:
        self.grab_release()
        self.destroy()
