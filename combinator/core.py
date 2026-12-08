"""Pure combinatorial engine for Combinator.

Ported from the Java 2.0 sources (``combinator.CombGenerator``) without any
GUI or I/O dependencies. The engine can count solutions, estimate the output
size and stream the generated solutions.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from math import comb, perm
from typing import Protocol


class CombinatorError(ValueError):
    """Base class for errors raised by the engine."""


class InvalidSpecError(CombinatorError):
    """Raised when a specification is inconsistent."""


class Mode(StrEnum):
    """The four ways of building solutions from a single element list."""

    ARRANGE = "arrange"
    ARRANGE_REPEAT = "arrange-repeat"
    CHOOSE = "choose"
    CHOOSE_REPEAT = "choose-repeat"

    @property
    def repeats(self) -> bool:
        """Whether elements may be reused within one solution."""
        return self in (Mode.ARRANGE_REPEAT, Mode.CHOOSE_REPEAT)

    @property
    def ordered(self) -> bool:
        """Whether the order of elements matters."""
        return self in (Mode.ARRANGE, Mode.ARRANGE_REPEAT)


@dataclass(frozen=True, slots=True)
class Separators:
    """Text placed around and between the elements of a solution."""

    before: str = ""
    between: str = ""
    after: str = "\n"

    @classmethod
    def from_text(
        cls, before: str = "", between: str = "", after: str = "\n"
    ) -> Separators:
        """Build separators from user input, expanding [CR], [LF] and [TAB]."""

        def expand(text: str) -> str:
            return (
                text.replace("[CR]", "\r")
                .replace("[LF]", "\n")
                .replace("[TAB]", "\t")
            )

        return cls(expand(before), expand(between), expand(after))


class Spec(Protocol):
    """Common interface of :class:`LinearSpec` and :class:`CartesianSpec`."""

    def solution_count(self) -> int: ...

    def estimated_output_bytes(self) -> int: ...

    def solutions(self) -> Iterator[str]: ...


def count_for_length(element_count: int, length: int, mode: Mode) -> int:
    """Number of solutions of exactly *length* elements."""
    match mode:
        case Mode.ARRANGE:
            return perm(element_count, length)
        case Mode.ARRANGE_REPEAT:
            return element_count**length
        case Mode.CHOOSE:
            return comb(element_count, length)
        case Mode.CHOOSE_REPEAT:
            return comb(element_count + length - 1, length)
    raise AssertionError(f"unhandled mode: {mode}")


def _iter_tuples(
    elements: Sequence[str], length: int, mode: Mode
) -> Iterator[tuple[str, ...]]:
    match mode:
        case Mode.ARRANGE:
            return itertools.permutations(elements, length)
        case Mode.ARRANGE_REPEAT:
            return itertools.product(elements, repeat=length)
        case Mode.CHOOSE:
            return itertools.combinations(elements, length)
        case Mode.CHOOSE_REPEAT:
            return itertools.combinations_with_replacement(elements, length)
    raise AssertionError(f"unhandled mode: {mode}")


def _byte_length(text: str) -> int:
    return len(text.encode("utf-8"))


def format_count(count: int) -> str:
    """Format a solution count with thousands separators."""
    return f"{count:,}"


_SIZE_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")


def format_size(size: int) -> str:
    """Format a byte count using binary (1024-based) units."""
    if size < 0:
        raise ValueError("size must not be negative")

    value = Decimal(size)
    unit = _SIZE_UNITS[0]
    for unit in _SIZE_UNITS:
        if value < 1024 or unit == _SIZE_UNITS[-1]:
            break
        value /= 1024

    if unit == "B":
        return f"{int(value)} B"
    return f"{value.quantize(Decimal('0.01'))} {unit}"


@dataclass(frozen=True, slots=True)
class LinearSpec:
    """A request to arrange or choose elements of one list.

    ``min_length`` and ``max_length`` are inclusive; all lengths in between
    are generated.
    """

    elements: Sequence[str]
    mode: Mode = Mode.ARRANGE
    min_length: int = 1
    max_length: int = 1
    separators: Separators = field(default_factory=Separators)

    def __post_init__(self) -> None:
        object.__setattr__(self, "elements", tuple(self.elements))
        self.validate()

    def validate(self) -> None:
        if not self.elements:
            raise InvalidSpecError("at least one element is required")
        if self.min_length < 1:
            raise InvalidSpecError("min_length must be at least 1")
        if self.max_length < self.min_length:
            raise InvalidSpecError("max_length must not be smaller than min_length")
        if not self.mode.repeats and self.max_length > len(self.elements):
            raise InvalidSpecError(
                "max_length cannot exceed the number of elements "
                f"({len(self.elements)}) when repetition is not allowed"
            )

    def solution_count(self) -> int:
        n = len(self.elements)
        return sum(
            count_for_length(n, length, self.mode)
            for length in range(self.min_length, self.max_length + 1)
        )

    def estimated_output_bytes(self) -> int:
        """Exact UTF-8 size of the generated output, without generating it."""
        n = len(self.elements)
        element_bytes = sum(_byte_length(element) for element in self.elements)
        fixed_bytes = _byte_length(self.separators.before) + _byte_length(
            self.separators.after
        )
        between_bytes = _byte_length(self.separators.between)

        total = 0
        for length in range(self.min_length, self.max_length + 1):
            count = count_for_length(n, length, self.mode)
            # Every element occurs equally often in a complete solution set.
            occurrences = count * length // n
            total += occurrences * element_bytes
            total += count * (fixed_bytes + between_bytes * (length - 1))
        return total

    def solutions(self) -> Iterator[str]:
        before = self.separators.before
        between = self.separators.between
        after = self.separators.after

        for length in range(self.min_length, self.max_length + 1):
            for items in _iter_tuples(self.elements, length, self.mode):
                yield f"{before}{between.join(items)}{after}"


@dataclass(frozen=True, slots=True)
class CartesianSpec:
    """A request to build the Cartesian product of two element lists."""

    left: Sequence[str]
    right: Sequence[str]
    separators: Separators = field(default_factory=Separators)

    def __post_init__(self) -> None:
        object.__setattr__(self, "left", tuple(self.left))
        object.__setattr__(self, "right", tuple(self.right))
        if not self.left:
            raise InvalidSpecError("the left list must not be empty")
        if not self.right:
            raise InvalidSpecError("the right list must not be empty")

    def solution_count(self) -> int:
        return len(self.left) * len(self.right)

    def estimated_output_bytes(self) -> int:
        left_bytes = sum(_byte_length(element) for element in self.left)
        right_bytes = sum(_byte_length(element) for element in self.right)
        count = self.solution_count()
        separator_bytes = (
            _byte_length(self.separators.before)
            + _byte_length(self.separators.between)
            + _byte_length(self.separators.after)
        )
        return (
            len(self.right) * left_bytes
            + len(self.left) * right_bytes
            + count * separator_bytes
        )

    def solutions(self) -> Iterator[str]:
        before = self.separators.before
        between = self.separators.between
        after = self.separators.after

        for left, right in itertools.product(self.left, self.right):
            yield f"{before}{left}{between}{right}{after}"
