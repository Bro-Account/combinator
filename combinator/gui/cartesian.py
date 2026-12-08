"""Cartesian-product dialog."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from ..core import CartesianSpec, InvalidSpecError, Separators
from ..i18n import _
from .common import (
    StatusBar,
    center_on_parent,
    choose_save_path,
    read_elements,
    update_preview,
    write_spec,
)
from .preview import PreviewDialog


class CartesianDialog(tk.Toplevel):
    """Modal dialog building the Cartesian product of two element files."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.title(_("Cartesian product"))
        self.transient(master)
        self.resizable(False, False)
        self.grab_set()

        self._directory: str | None = None
        self.left_elements: list[str] = []
        self.right_elements: list[str] = []

        self.left_path_var = tk.StringVar()
        self.right_path_var = tk.StringVar()
        self.before_var = tk.StringVar()
        self.between_var = tk.StringVar()
        self.after_var = tk.StringVar(value="[LF]")
        self.output_var = tk.StringVar()
        self.count_var = tk.StringVar()
        self.size_var = tk.StringVar()

        self._build_widgets()

        for var in (self.before_var, self.between_var, self.after_var):
            var.trace_add("write", lambda *_: self._update_preview())

        center_on_parent(self, master)

    def _build_widgets(self) -> None:
        frame = ttk.Frame(self, padding=8)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        for row, (label, path_var, side) in enumerate(
            (
                (_("Left file:"), self.left_path_var, "left"),
                (_("Right file:"), self.right_path_var, "right"),
            )
        ):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w")
            ttk.Entry(frame, textvariable=path_var, state="readonly").grid(
                row=row, column=1, sticky="ew", padx=(8, 4)
            )
            ttk.Button(
                frame,
                text=_("Browse…"),
                command=lambda target=side: self._choose_file(target),
            ).grid(row=row, column=2)

        separator_frame = ttk.LabelFrame(frame, text=_("Separators"))
        separator_frame.grid(
            row=2, column=0, columnspan=3, sticky="ew", pady=(8, 4)
        )
        separator_frame.columnconfigure(1, weight=1)
        for row, (label, var) in enumerate(
            (
                (_("Before each solution:"), self.before_var),
                (_("Between elements:"), self.between_var),
                (_("After each solution:"), self.after_var),
            )
        ):
            ttk.Label(separator_frame, text=label).grid(
                row=row, column=0, sticky="w", padx=(4, 0)
            )
            ttk.Entry(separator_frame, textvariable=var).grid(
                row=row, column=1, sticky="ew", padx=4, pady=1
            )

        preview_frame = ttk.LabelFrame(frame, text=_("Preview"))
        preview_frame.grid(row=3, column=0, columnspan=3, sticky="ew", pady=4)
        ttk.Label(preview_frame, text=_("Solutions:")).grid(
            row=0, column=0, sticky="w", padx=(4, 0)
        )
        ttk.Label(preview_frame, textvariable=self.count_var, width=20).grid(
            row=0, column=1, sticky="w"
        )
        ttk.Label(preview_frame, text=_("Estimated size:")).grid(
            row=0, column=2, sticky="w", padx=(16, 0)
        )
        ttk.Label(preview_frame, textvariable=self.size_var, width=14).grid(
            row=0, column=3, sticky="w", padx=(0, 4)
        )

        ttk.Label(frame, text=_("Output file:")).grid(
            row=4, column=0, sticky="w"
        )
        ttk.Entry(frame, textvariable=self.output_var).grid(
            row=4, column=1, sticky="ew", padx=(8, 4)
        )
        ttk.Button(
            frame, text=_("Save as…"), command=self._choose_output
        ).grid(row=4, column=2)

        action_row = ttk.Frame(frame)
        action_row.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        ttk.Button(action_row, text=_("Generate"), command=self._generate).pack(
            side="right"
        )
        ttk.Button(action_row, text=_("Preview"), command=self._preview).pack(
            side="right", padx=(0, 4)
        )
        ttk.Button(action_row, text=_("Close"), command=self.destroy).pack(
            side="right", padx=(0, 4)
        )

        self.status = StatusBar(frame)
        self.status.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(4, 0))

    def _choose_file(self, side: str) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title=_("Choose element file"),
            initialdir=self._directory,
            filetypes=[(_("Text files"), "*.txt"), (_("All files"), "*.*")],
        )
        if not path:
            return

        try:
            elements = read_elements(path)
        except OSError as exc:
            self.status.show(
                _("Could not read the file: {error}").format(error=exc), "error"
            )
            return

        self._directory = str(Path(path).parent)
        if side == "left":
            self.left_elements = elements
            self.left_path_var.set(path)
        else:
            self.right_elements = elements
            self.right_path_var.set(path)
        self._update_preview()

    def _choose_output(self) -> None:
        path = choose_save_path(self, self._directory, "CartProduct.txt")
        if path:
            self.output_var.set(path)

    def _spec(self) -> CartesianSpec | None:
        if not self.left_elements or not self.right_elements:
            return None
        try:
            return CartesianSpec(
                left=self.left_elements,
                right=self.right_elements,
                separators=Separators.from_text(
                    self.before_var.get(),
                    self.between_var.get(),
                    self.after_var.get(),
                ),
            )
        except InvalidSpecError:
            return None

    def _update_preview(self) -> None:
        update_preview(self._spec(), self.count_var, self.size_var)

    def _preview(self) -> None:
        spec = self._spec()
        if spec is None:
            self.status.show(_("Please choose both input files."), "error")
            return
        PreviewDialog(self, spec)

    def _generate(self) -> None:
        spec = self._spec()
        if spec is None:
            self.status.show(_("Please choose both input files."), "error")
            return

        path = self.output_var.get().strip()
        if not path:
            path = choose_save_path(self, self._directory, "CartProduct.txt")
            if not path:
                return
            self.output_var.set(path)

        write_spec(self, spec, path, self.status)
