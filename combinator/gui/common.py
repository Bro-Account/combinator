"""Shared helpers for the Tkinter GUI."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from ..core import Spec, format_count, format_size
from ..files import read_element_lines
from ..i18n import _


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


def read_elements(parent, path: str) -> list[str] | None:
    """Read element lines, showing an error dialog on failure."""
    try:
        return read_element_lines(Path(path))
    except OSError as exc:
        messagebox.showerror(
            _("Error"),
            _("Could not read the file: {error}").format(error=exc),
            parent=parent,
        )
        return None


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


def write_spec(parent, spec: Spec, path: str) -> bool:
    """Write all solutions to *path*, asking before overwriting."""
    target = Path(path)
    if target.exists() and not messagebox.askyesno(
        _("Overwrite file?"),
        _("The file already exists. Do you want to overwrite it?"),
        parent=parent,
    ):
        return False

    try:
        with target.open("w", encoding="utf-8", newline="") as stream:
            for solution in spec.solutions():
                stream.write(solution)
    except OSError as exc:
        messagebox.showerror(
            _("Error"),
            _("Could not create the file: {error}").format(error=exc),
            parent=parent,
        )
        return False

    messagebox.showinfo(
        _("Done"), _("The file was created successfully."), parent=parent
    )
    return True
