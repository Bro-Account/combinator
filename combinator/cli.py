"""Command-line interface for Combinator."""

from __future__ import annotations

import argparse
import errno
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .core import (
    CartesianSpec,
    CombinatorError,
    InvalidSpecError,
    LinearSpec,
    Mode,
    Separators,
    Spec,
    format_count,
    format_size,
)
from .files import read_element_lines
from .i18n import setup


def _add_element_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-e",
        "--element",
        action="append",
        default=[],
        metavar="TEXT",
        help="add an element (repeatable)",
    )
    parser.add_argument(
        "-f",
        "--file",
        action="append",
        default=[],
        type=Path,
        metavar="FILE",
        help="read elements from FILE, one per line (repeatable, '-' for stdin)",
    )
    parser.add_argument(
        "-m",
        "--multi",
        metavar="TEXT",
        help="add every character of TEXT as its own element",
    )


def _add_length_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--min",
        dest="min_length",
        type=int,
        default=1,
        metavar="N",
        help="minimum solution length (default: 1)",
    )
    parser.add_argument(
        "--max",
        dest="max_length",
        type=int,
        metavar="N",
        help="maximum solution length (default: number of elements; required with --repeat)",
    )


def _add_separator_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--before",
        default="",
        help="text before each solution ([CR], [LF] and [TAB] are expanded)",
    )
    parser.add_argument(
        "--between",
        default="",
        help="text between the elements of a solution",
    )
    parser.add_argument(
        "--after",
        default="\n",
        help="text after each solution (default: newline)",
    )


def _add_output_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="FILE",
        help="write solutions to FILE instead of stdout ('-' means stdout)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite FILE if it already exists",
    )
    parser.add_argument(
        "--count-only",
        action="store_true",
        help="print the solution count and estimated output size instead of generating",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="combinator",
        description=(
            "Generate arrangements, selections and Cartesian products of elements."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument(
        "--lang",
        metavar="LANG",
        help="UI language for the GUI, e.g. 'en' (default) or 'de'",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name, help_text, base_mode in (
        ("arrange", "ordered arrangements (the order of elements matters)", Mode.ARRANGE),
        ("choose", "unordered selections (the order does not matter)", Mode.CHOOSE),
    ):
        sub = subparsers.add_parser(name, help=help_text, description=help_text)
        _add_element_options(sub)
        _add_length_options(sub)
        _add_separator_options(sub)
        _add_output_options(sub)
        sub.add_argument(
            "--repeat",
            action="store_true",
            help="allow an element to be reused within one solution",
        )
        sub.set_defaults(handler=_run_linear, base_mode=base_mode)

    sub = subparsers.add_parser(
        "cartesian",
        help="Cartesian product of two element lists",
        description="Combine every element of the left list with every element of the right list.",
    )
    sub.add_argument(
        "left",
        type=Path,
        help="file with the left-hand elements, one per line ('-' for stdin)",
    )
    sub.add_argument(
        "right",
        type=Path,
        help="file with the right-hand elements, one per line ('-' for stdin)",
    )
    _add_separator_options(sub)
    _add_output_options(sub)
    sub.set_defaults(handler=_run_cartesian)

    sub = subparsers.add_parser(
        "gui",
        help="open the graphical interface",
        description="Open the graphical interface.",
    )
    sub.set_defaults(handler=_run_gui)

    return parser


def _read_elements(path: Path) -> list[str]:
    if str(path) == "-":
        return [line.rstrip("\r\n") for line in sys.stdin if line.rstrip("\r\n")]

    try:
        return read_element_lines(path)
    except OSError as exc:
        raise CombinatorError(f"cannot read {path}: {exc}") from exc


def _collect_elements(args: argparse.Namespace) -> tuple[str, ...]:
    elements = list(args.element)
    if args.multi:
        elements.extend(args.multi)
    for path in args.file:
        elements.extend(_read_elements(path))
    return tuple(elements)


def _separators(args: argparse.Namespace) -> Separators:
    return Separators.from_text(args.before, args.between, args.after)


def _emit(spec: Spec, args: argparse.Namespace) -> int:
    count = spec.solution_count()
    size = spec.estimated_output_bytes()

    if args.count_only:
        print(
            f"{format_count(count)} solutions, "
            f"estimated size {format_size(size)}"
        )
        return 0

    if args.output is None or str(args.output) == "-":
        out = sys.stdout
        close = False
    else:
        open_mode = "w" if args.force else "x"
        try:
            out = args.output.open(open_mode, encoding="utf-8", newline="")
        except FileExistsError:
            print(
                f"error: {args.output} already exists (use --force to overwrite)",
                file=sys.stderr,
            )
            return 1
        except OSError as exc:
            print(f"error: cannot write {args.output}: {exc}", file=sys.stderr)
            return 1
        close = True

    try:
        for solution in spec.solutions():
            out.write(solution)
        out.flush()
    except OSError as exc:
        # A closed pipe (e.g. piping into `head`) is not an error. Windows can
        # report it as EINVAL instead of EPIPE.
        if exc.errno not in (errno.EPIPE, errno.EINVAL):
            raise
        # Avoid a second error when the interpreter flushes stdout at exit.
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        return 0
    finally:
        if close:
            out.close()

    return 0


def _run_linear(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    mode = args.base_mode
    if args.repeat:
        mode = (
            Mode.ARRANGE_REPEAT
            if mode is Mode.ARRANGE
            else Mode.CHOOSE_REPEAT
        )

    try:
        elements = _collect_elements(args)
    except CombinatorError as exc:
        parser.error(str(exc))

    max_length = args.max_length
    if max_length is None:
        if args.repeat:
            parser.error("--max is required together with --repeat")
        max_length = len(elements)

    try:
        spec = LinearSpec(
            elements=elements,
            mode=mode,
            min_length=args.min_length,
            max_length=max_length,
            separators=_separators(args),
        )
    except InvalidSpecError as exc:
        parser.error(str(exc))

    return _emit(spec, args)


def _run_cartesian(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    if str(args.left) == "-" and str(args.right) == "-":
        parser.error("only one input can be read from stdin")

    try:
        spec = CartesianSpec(
            left=_read_elements(args.left),
            right=_read_elements(args.right),
            separators=_separators(args),
        )
    except CombinatorError as exc:
        parser.error(str(exc))

    return _emit(spec, args)


def _run_gui(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    try:
        from .gui import run
    except ImportError as exc:
        parser.error(f"the GUI is not available: {exc}")
    return run()


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup(args.lang)
    try:
        return args.handler(args, parser)
    except KeyboardInterrupt:
        return 130
