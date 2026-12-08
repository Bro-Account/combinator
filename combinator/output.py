"""Writing generated solutions to streams and files."""

from __future__ import annotations

import os
import tempfile
import threading
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import TextIO

from .core import Spec


class CancelledError(Exception):
    """Raised when writing solutions was cancelled."""


def write_solutions(
    spec: Spec,
    stream: TextIO,
    *,
    progress: Callable[[int], None] | None = None,
    cancel: threading.Event | None = None,
    chunk_size: int = 1000,
) -> int:
    """Write every solution of *spec* to *stream*.

    ``progress`` is called with the number of written solutions every
    ``chunk_size`` items and once at the end. If ``cancel`` is set, writing
    stops with :class:`CancelledError`. Returns the number of written items.
    """
    written = 0
    for solution in spec.solutions():
        if cancel is not None and cancel.is_set():
            raise CancelledError
        stream.write(solution)
        written += 1
        if progress is not None and written % chunk_size == 0:
            progress(written)

    if progress is not None:
        progress(written)
    return written


def write_spec_to_file(
    spec: Spec,
    target: Path,
    *,
    progress: Callable[[int], None] | None = None,
    cancel: threading.Event | None = None,
    chunk_size: int = 1000,
) -> int:
    """Write *spec* to *target* atomically.

    The solutions go into a temporary file next to the target; only a
    successful, complete run replaces the target. A cancelled or failed run
    leaves the previous target untouched and removes the temporary file.
    """
    target = Path(target)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f"{target.name}.", suffix=".part", dir=target.parent
    )
    try:
        stream = os.fdopen(descriptor, "w", encoding="utf-8", newline="")
    except BaseException:
        os.close(descriptor)
        with suppress(OSError):
            os.unlink(temporary_name)
        raise

    try:
        with stream:
            written = write_solutions(
                spec,
                stream,
                progress=progress,
                cancel=cancel,
                chunk_size=chunk_size,
            )
        os.replace(temporary_name, target)
        return written
    except BaseException:
        with suppress(OSError):
            os.unlink(temporary_name)
        raise
