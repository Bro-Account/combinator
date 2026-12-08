"""Small file helpers shared by the CLI and the GUI."""

from __future__ import annotations

from pathlib import Path


def read_element_lines(path: Path | str) -> list[str]:
    """Read a UTF-8 text file, returning its non-empty lines as elements."""
    with Path(path).open(encoding="utf-8") as stream:
        return [line.rstrip("\r\n") for line in stream if line.rstrip("\r\n")]
