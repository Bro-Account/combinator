"""Dialog for adding a text character by character."""

from __future__ import annotations

import tkinter as tk
from string import ascii_lowercase, ascii_uppercase, digits
from tkinter import ttk

from ..i18n import _
from .common import center_on_parent


class MultiInputDialog(tk.Toplevel):
    """Modal dialog collecting characters to append to the element list."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.title(_("Multi input"))
        self.transient(master)
        self.resizable(False, False)
        self.result: list[str] = []

        frame = ttk.Frame(self, padding=8)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame, text=_("Every character will be added as one element:")
        ).pack(anchor="w")

        self.text = tk.Text(frame, width=36, height=5, wrap="word")
        self.text.pack(fill="both", expand=True, pady=(4, 4))

        class_row = ttk.Frame(frame)
        class_row.pack(fill="x")
        for label, characters in (
            ("ABC", ascii_uppercase),
            ("abc", ascii_lowercase),
            ("123", digits),
            (_("Umlauts"), "ÄÖÜäöüß"),
        ):
            ttk.Button(
                class_row,
                text=label,
                command=lambda chars=characters: self._append(chars),
            ).pack(side="left", padx=(0, 4))

        action_row = ttk.Frame(frame)
        action_row.pack(fill="x", pady=(8, 0))
        ttk.Button(action_row, text=_("OK"), command=self._ok).pack(side="right")
        ttk.Button(action_row, text=_("Cancel"), command=self.destroy).pack(
            side="right", padx=(0, 4)
        )

        self.text.focus_set()
        self.grab_set()
        center_on_parent(self, master)

    def _append(self, characters: str) -> None:
        self.text.insert("end", characters)

    def _ok(self) -> None:
        text = self.text.get("1.0", "end-1c")
        text = text.replace("\r", "").replace("\n", "")
        self.result = list(text)
        self.destroy()
