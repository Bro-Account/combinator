"""Combinator - arrangements, selections and Cartesian products.

Python port of the Java application, with a Tkinter GUI, a command-line
interface and an English-first, gettext-based translation layer.
"""

from .core import (
    CartesianSpec,
    CombinatorError,
    InvalidSpecError,
    LinearSpec,
    Mode,
    Separators,
    count_for_length,
    format_count,
    format_size,
)

__version__ = "3.0.0"

__all__ = [
    "CartesianSpec",
    "CombinatorError",
    "InvalidSpecError",
    "LinearSpec",
    "Mode",
    "Separators",
    "count_for_length",
    "format_count",
    "format_size",
    "__version__",
]
