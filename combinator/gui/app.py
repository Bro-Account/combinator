"""Main window of the Tkinter GUI."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from ..core import (
    InvalidSpecError,
    LinearSpec,
    Mode,
    Separators,
)
from ..i18n import _
from .cartesian import CartesianDialog
from .common import (
    StatusBar,
    choose_save_path,
    read_elements,
    update_preview,
    write_spec,
)
from .multi_input import MultiInputDialog
from .preview import PreviewDialog


class CombinatorApp(tk.Tk):
    """Main window: element list, mode, length range and output."""

    def __init__(self) -> None:
        super().__init__()
        self.title(_("Combinator"))
        # Compact like the original: allow growing vertically, not horizontally.
        self.resizable(False, True)

        self.elements: list[str] = []
        self._directory: str | None = None
        self._suspend_preview = False

        self.mode_var = tk.StringVar(value=Mode.ARRANGE.value)
        self.min_var = tk.IntVar(value=1)
        self.max_var = tk.IntVar(value=1)
        self.before_var = tk.StringVar()
        self.between_var = tk.StringVar()
        self.after_var = tk.StringVar(value="[LF]")
        self.output_var = tk.StringVar()
        self.new_element_var = tk.StringVar()
        self.element_count_var = tk.StringVar(value="0")
        self.solution_count_var = tk.StringVar()
        self.size_var = tk.StringVar()

        self._build_widgets()
        self._attach_traces()
        self._sync_length_bounds()

    # ------------------------------------------------------------------ UI

    def _build_widgets(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # Element list and buttons ------------------------------------
        element_frame = ttk.LabelFrame(self, text=_("Elements"))
        element_frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=(8, 4))
        element_frame.columnconfigure(0, weight=1)
        element_frame.rowconfigure(0, weight=1)

        list_frame = ttk.Frame(element_frame)
        list_frame.grid(row=0, column=0, sticky="nsew")
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.element_list = tk.Listbox(
            list_frame, height=8, exportselection=False
        )
        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.element_list.yview
        )
        self.element_list.configure(yscrollcommand=scrollbar.set)
        self.element_list.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.element_list.bind(
            "<Delete>", lambda _event: self._delete_element()
        )

        entry_row = ttk.Frame(element_frame)
        entry_row.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        entry_row.columnconfigure(0, weight=1)
        entry = ttk.Entry(entry_row, textvariable=self.new_element_var)
        entry.grid(row=0, column=0, sticky="ew")
        entry.bind("<Return>", lambda _event: self._add_element())
        ttk.Label(
            entry_row,
            textvariable=self.element_count_var,
            width=6,
            anchor="e",
        ).grid(row=0, column=1, padx=(4, 0))

        button_frame = ttk.Frame(element_frame)
        button_frame.grid(row=0, column=1, rowspan=2, sticky="ns", padx=(8, 0))
        for label, command in (
            (_("Add"), self._add_element),
            (_("Delete"), self._delete_element),
            (_("Multi…"), self._open_multi),
            (_("Import…"), self._import_elements),
            (_("Clear"), self._clear_elements),
        ):
            ttk.Button(button_frame, text=label, command=command).pack(
                fill="x", pady=1
            )

        # Mode ---------------------------------------------------------
        mode_frame = ttk.LabelFrame(self, text=_("Mode"))
        mode_frame.grid(row=1, column=0, sticky="ew", padx=8, pady=4)

        arrange_frame = ttk.Frame(mode_frame)
        arrange_frame.grid(row=0, column=0, sticky="w", padx=(4, 24), pady=4)
        ttk.Label(
            arrange_frame, text=_("Arrangement (order matters)")
        ).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(
            arrange_frame,
            text=_("without repetition"),
            variable=self.mode_var,
            value=Mode.ARRANGE.value,
        ).grid(row=1, column=0, sticky="w", padx=(8, 0))
        ttk.Radiobutton(
            arrange_frame,
            text=_("with repetition"),
            variable=self.mode_var,
            value=Mode.ARRANGE_REPEAT.value,
        ).grid(row=2, column=0, sticky="w", padx=(8, 0))

        choose_frame = ttk.Frame(mode_frame)
        choose_frame.grid(row=0, column=1, sticky="w", padx=(0, 4), pady=4)
        ttk.Label(
            choose_frame, text=_("Selection (order does not matter)")
        ).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Radiobutton(
            choose_frame,
            text=_("without repetition"),
            variable=self.mode_var,
            value=Mode.CHOOSE.value,
        ).grid(row=1, column=0, sticky="w", padx=(8, 0))
        ttk.Radiobutton(
            choose_frame,
            text=_("with repetition"),
            variable=self.mode_var,
            value=Mode.CHOOSE_REPEAT.value,
        ).grid(row=2, column=0, sticky="w", padx=(8, 0))

        # Length range -------------------------------------------------
        length_frame = ttk.LabelFrame(self, text=_("Solution length"))
        length_frame.grid(row=2, column=0, sticky="ew", padx=8, pady=4)
        ttk.Label(length_frame, text=_("at least")).grid(
            row=0, column=0, padx=(4, 4), pady=4
        )
        self.min_spin = ttk.Spinbox(
            length_frame, from_=1, to=1, width=6, textvariable=self.min_var
        )
        self.min_spin.grid(row=0, column=1)
        ttk.Label(length_frame, text=_("and at most")).grid(
            row=0, column=2, padx=4
        )
        self.max_spin = ttk.Spinbox(
            length_frame, from_=1, to=1, width=6, textvariable=self.max_var
        )
        self.max_spin.grid(row=0, column=3)
        ttk.Label(length_frame, text=_("elements")).grid(
            row=0, column=4, padx=(4, 0)
        )

        # Separators ---------------------------------------------------
        separator_frame = ttk.LabelFrame(self, text=_("Separators"))
        separator_frame.grid(row=3, column=0, sticky="ew", padx=8, pady=4)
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

        # Preview ------------------------------------------------------
        preview_frame = ttk.LabelFrame(self, text=_("Preview"))
        preview_frame.grid(row=4, column=0, sticky="ew", padx=8, pady=4)
        ttk.Label(preview_frame, text=_("Solutions:")).grid(
            row=0, column=0, sticky="w", padx=(4, 0)
        )
        ttk.Label(
            preview_frame, textvariable=self.solution_count_var, width=20
        ).grid(row=0, column=1, sticky="w")
        ttk.Label(preview_frame, text=_("Estimated size:")).grid(
            row=0, column=2, sticky="w", padx=(16, 0)
        )
        ttk.Label(preview_frame, textvariable=self.size_var, width=14).grid(
            row=0, column=3, sticky="w", padx=(0, 4)
        )

        # Output -------------------------------------------------------
        output_frame = ttk.Frame(self)
        output_frame.grid(row=5, column=0, sticky="ew", padx=8, pady=4)
        output_frame.columnconfigure(1, weight=1)
        ttk.Label(output_frame, text=_("Output file:")).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Entry(output_frame, textvariable=self.output_var).grid(
            row=0, column=1, sticky="ew", padx=(8, 4)
        )
        ttk.Button(
            output_frame, text=_("Save as…"), command=self._choose_output
        ).grid(row=0, column=2)

        # Actions ------------------------------------------------------
        action_frame = ttk.Frame(self)
        action_frame.grid(row=6, column=0, sticky="ew", padx=8, pady=(4, 4))
        ttk.Button(
            action_frame, text=_("A × B"), command=self._open_cartesian
        ).pack(side="left")
        ttk.Button(
            action_frame, text=_("Exit"), command=self.destroy
        ).pack(side="left", padx=(4, 0))
        ttk.Button(
            action_frame, text=_("Generate"), command=self._generate
        ).pack(side="right")
        ttk.Button(
            action_frame, text=_("Preview"), command=self._preview
        ).pack(side="right", padx=(0, 4))

        self.status = StatusBar(self)
        self.status.grid(row=7, column=0, sticky="ew", padx=8, pady=(0, 8))

    def _attach_traces(self) -> None:
        self.mode_var.trace_add("write", lambda *_: self._mode_changed())
        self.min_var.trace_add("write", lambda *_: self._min_changed())
        self.max_var.trace_add("write", lambda *_: self._max_changed())
        for var in (self.before_var, self.between_var, self.after_var):
            var.trace_add("write", lambda *_: self._update_preview())

    # --------------------------------------------------------------- state

    def _mode(self) -> Mode:
        return Mode(self.mode_var.get())

    def _separators(self) -> Separators:
        return Separators.from_text(
            self.before_var.get(),
            self.between_var.get(),
            self.after_var.get(),
        )

    def _sync_length_bounds(self) -> None:
        self._suspend_preview = True
        try:
            limit = 10**9 if self._mode().repeats else max(len(self.elements), 1)
            self.min_spin.configure(to=limit)
            self.max_spin.configure(to=limit)
            if self.min_var.get() > limit:
                self.min_var.set(limit)
            if self.max_var.get() > limit:
                self.max_var.set(limit)
            if self.max_var.get() < self.min_var.get():
                self.max_var.set(self.min_var.get())
        except tk.TclError:
            pass
        finally:
            self._suspend_preview = False
        self._update_preview()

    def _mode_changed(self) -> None:
        if not self._suspend_preview:
            self._sync_length_bounds()

    def _min_changed(self) -> None:
        if self._suspend_preview:
            return
        try:
            minimum, maximum = self.min_var.get(), self.max_var.get()
        except tk.TclError:
            return
        if maximum < minimum:
            self._suspend_preview = True
            self.max_var.set(minimum)
            self._suspend_preview = False
        self._update_preview()

    def _max_changed(self) -> None:
        if self._suspend_preview:
            return
        try:
            minimum, maximum = self.min_var.get(), self.max_var.get()
        except tk.TclError:
            return
        if maximum < minimum:
            self._suspend_preview = True
            self.min_var.set(maximum)
            self._suspend_preview = False
        self._update_preview()

    def _build_spec(self) -> LinearSpec | None:
        try:
            return LinearSpec(
                elements=tuple(self.elements),
                mode=self._mode(),
                min_length=self.min_var.get(),
                max_length=self.max_var.get(),
                separators=self._separators(),
            )
        except (InvalidSpecError, tk.TclError):
            return None

    def _update_preview(self) -> None:
        if self._suspend_preview:
            return
        update_preview(self._build_spec(), self.solution_count_var, self.size_var)

    # ------------------------------------------------------------- actions

    def _refresh_elements(self) -> None:
        self.element_list.delete(0, "end")
        for element in self.elements:
            self.element_list.insert("end", element)
        self.element_count_var.set(str(len(self.elements)))
        self._sync_length_bounds()

    def _add_element(self) -> None:
        text = self.new_element_var.get()
        if text:
            self.elements.append(text)
            self.new_element_var.set("")
            self._refresh_elements()

    def _delete_element(self) -> None:
        selection = self.element_list.curselection()
        if selection:
            del self.elements[selection[0]]
            self._refresh_elements()

    def _clear_elements(self) -> None:
        self.elements.clear()
        self._refresh_elements()

    def _import_elements(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title=_("Import elements"),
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
        self.elements.extend(elements)
        self._refresh_elements()

    def _open_multi(self) -> None:
        dialog = MultiInputDialog(self)
        self.wait_window(dialog)
        if dialog.result:
            self.elements.extend(dialog.result)
            self._refresh_elements()

    def _choose_output(self) -> None:
        path = choose_save_path(self, self._directory)
        if path:
            self.output_var.set(path)

    def _open_cartesian(self) -> None:
        CartesianDialog(self)

    def _preview(self) -> None:
        spec = self._build_spec()
        if spec is None:
            self.status.show(
                _("Please check the elements and the length range."), "error"
            )
            return
        PreviewDialog(self, spec)

    def _generate(self) -> None:
        spec = self._build_spec()
        if spec is None:
            self.status.show(
                _("Please check the elements and the length range."), "error"
            )
            return

        path = self.output_var.get().strip()
        if not path:
            path = choose_save_path(self, self._directory)
            if not path:
                return
            self.output_var.set(path)

        write_spec(self, spec, path, self.status)


def run() -> int:
    app = CombinatorApp()
    app.mainloop()
    return 0
