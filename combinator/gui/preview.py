"""Preview of the first solutions."""

from __future__ import annotations

import itertools
import tkinter as tk
from tkinter import ttk

from ..core import Spec, format_count
from ..i18n import _
from .common import center_on_parent

PREVIEW_LIMIT = 1000


class PreviewDialog(tk.Toplevel):
    """Modal dialog showing the first PREVIEW_LIMIT solutions."""

    def __init__(self, master: tk.Misc, spec: Spec) -> None:
        super().__init__(master)
        self.title(_("Preview"))
        self.transient(master)
        self.grab_set()

        total = spec.solution_count()
        shown = min(total, PREVIEW_LIMIT)

        frame = ttk.Frame(self, padding=8)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame,
            text=_("Showing the first {shown} of {total} solutions:").format(
                shown=format_count(shown), total=format_count(total)
            ),
        ).pack(anchor="w")

        text_frame = ttk.Frame(frame)
        text_frame.pack(fill="both", expand=True, pady=(4, 4))
        text_frame.columnconfigure(0, weight=1)
        text_frame.rowconfigure(0, weight=1)

        self.text = tk.Text(text_frame, width=48, height=18, wrap="none")
        vertical = ttk.Scrollbar(
            text_frame, orient="vertical", command=self.text.yview
        )
        horizontal = ttk.Scrollbar(
            text_frame, orient="horizontal", command=self.text.xview
        )
        self.text.configure(
            yscrollcommand=vertical.set, xscrollcommand=horizontal.set
        )
        self.text.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        preview = itertools.islice(spec.solutions(), PREVIEW_LIMIT)
        self.text.insert("1.0", "".join(preview))
        self.text.configure(state="disabled")

        ttk.Button(frame, text=_("Close"), command=self.destroy).pack(
            anchor="e", pady=(4, 0)
        )

        center_on_parent(self, master)
