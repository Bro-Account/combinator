"""Shared helpers for the Tkinter GUI."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..core import Spec, format_count, format_size
from ..files import read_element_lines
from ..i18n import _
from ..output import write_spec_to_file

ASYNC_THRESHOLD = 20_000


class StatusBar(ttk.Frame):
    """One-line status area for transient messages instead of modal boxes."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        style = ttk.Style(self)
        style.configure("StatusSuccess.TLabel", foreground="#1a7f37")
        style.configure("StatusError.TLabel", foreground="#b42318")

        self._label = ttk.Label(self, anchor="w")
        self._label.pack(fill="x")
        self._after_id: str | None = None

    def show(self, message: str, kind: str = "info", timeout: int = 8000) -> None:
        style = {
            "success": "StatusSuccess.TLabel",
            "error": "StatusError.TLabel",
        }.get(kind, "TLabel")
        self._label.configure(text=message, style=style)
        if self._after_id is not None:
            self.after_cancel(self._after_id)
        self._after_id = self.after(timeout, self.clear) if timeout else None

    def clear(self) -> None:
        self._after_id = None
        self._label.configure(text="")


def center_on_parent(window: tk.Toplevel, parent: tk.Misc) -> None:
    """Position *window* in the middle of *parent*."""
    window.update_idletasks()
    parent_width = parent.winfo_width() or parent.winfo_reqwidth()
    parent_height = parent.winfo_height() or parent.winfo_reqheight()
    x = parent.winfo_rootx() + (parent_width - window.winfo_width()) // 2
    y = parent.winfo_rooty() + (parent_height - window.winfo_height()) // 2
    window.geometry(f"+{max(x, 0)}+{max(y, 0)}")


def update_preview(spec: Spec | None, count_var, size_var) -> None:
    """Fill the preview variables for *spec*, or clear them if it is invalid."""
    if spec is None:
        count_var.set("")
        size_var.set("")
    else:
        count_var.set(format_count(spec.solution_count()))
        size_var.set(format_size(spec.estimated_output_bytes()))


def read_elements(path: str) -> list[str]:
    """Read element lines from *path*; raises OSError on failure."""
    return read_element_lines(Path(path))


def choose_save_path(
    parent, initialdir: str | None, initialfile: str = "Combinator.txt"
) -> str:
    return filedialog.asksaveasfilename(
        parent=parent,
        title=_("Choose output file"),
        initialdir=initialdir,
        initialfile=initialfile,
        defaultextension=".txt",
        filetypes=[(_("Text files"), "*.txt"), (_("All files"), "*.*")],
    )


def write_spec(
    parent, spec: Spec, path: str, status: StatusBar
) -> bool:
    """Write all solutions to *path*, asking before overwriting."""
    target = Path(path)
    if target.exists() and not messagebox.askyesno(
        _("Overwrite file?"),
        _("The file already exists. Do you want to overwrite it?"),
        parent=parent,
    ):
        return False

    if spec.solution_count() > ASYNC_THRESHOLD:
        from .progress import ProgressDialog

        dialog = ProgressDialog(parent, spec, target)
        parent.wait_window(dialog)
        if dialog.succeeded:
            status.show(_("The file was created successfully."), "success")
            return True
        if dialog.error is not None:
            status.show(
                _("Could not create the file: {error}").format(
                    error=dialog.error
                ),
                "error",
            )
        else:
            status.show(_("Cancelled."), "info")
        return False

    try:
        write_spec_to_file(spec, target)
    except OSError as exc:
        status.show(
            _("Could not create the file: {error}").format(error=exc), "error"
        )
        return False

    status.show(_("The file was created successfully."), "success")
    return True
