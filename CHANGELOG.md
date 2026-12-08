# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

The release before 3.0.0 was the Java version 2.0 (2011-02-21).

## [Unreleased]

## [3.0.0] - 2026-12-08

First release since the original Java 2.0. Combinator was ported to Python and
is now maintained as a dependency-free Python 3.11+ application.

### Added

- Complete Python port of the engine, CLI and GUI.
- Engine (`combinator/core.py`) covering arrangements and selections with or
  without repetition, the Cartesian product, solution counting and an exact
  UTF-8 output-size estimate.
- CLI with `arrange`, `choose`, `cartesian` and `gui` subcommands.
- Element sources `-e/--element`, `-f/--file` (including stdin via `-`) and
  `-m/--multi`.
- Separator options `--before`, `--between` and `--after`, including `[CR]`,
  `[LF]` and `[TAB]` expansion.
- File output with `-o/--output`, overwrite protection and `--force`.
- `--count-only` to show the solution count and estimated size without
  generating output.
- Tkinter GUI with the main window, Cartesian-product dialog, multi-character
  input, solution preview (first 1000 solutions), live count/size display and
  a status line.
- Background generation with a progress dialog and cancel button for large
  outputs.
- Atomic output writes: the target file is replaced only after a complete run.
- English-first gettext interface with a German translation.
- Unit test suite (`python -m unittest`), GitHub Actions CI (Windows/Linux,
  Python 3.11/3.13/3.15), translation tooling and a reproducible screenshot
  generator.
- Archive of the historical Java releases (1.0, 1.1, 2.0 Beta, 2.0) with
  SHA256 checksums under `archive/`.

### Changed

- CLI redesigned from the Java `--mode` flags to subcommands.
- Size estimate now counts exact UTF-8 bytes instead of characters.
- Default solution separator is a single LF; the Java version defaulted to
  CRLF.
- The solution preview is capped at the first 1000 solutions.
- License metadata aligned with the original project: GPL-3.0-only.
- Project moved to GitHub.

### Fixed

- CLI file output now actually writes a file; the Java `-o` option only
  pre-selected the output path in the GUI.
- Clear validation errors instead of NullPointerException /
  NumberFormatException (missing elements, invalid min/max, unreadable files,
  invalid output paths).
- `[CR]`/`[LF]` separators in command-line mode.
- Progress updates no longer flood the Tk event loop; cancelling leaves no
  partial file behind.
- GUI window is compact again (no forced wide minimum) and dialogs open
  centered over the main window.

### Removed

- The Java/NetBeans codebase as the active codebase (preserved under
  `archive/`).

### Compatibility

- Requires Python 3.11 or newer; no runtime dependencies.
- Same mathematical modes as Java 2.0: `varnorep` -> `arrange`,
  `varrep` -> `arrange --repeat`, `selnorep` -> `choose`,
  `selrep` -> `choose --repeat`, `cartes` -> `cartesian LEFT RIGHT`.
- GPLv3, as before.

[Unreleased]: https://github.com/Bro-Account/combinator/compare/v3.0.0...HEAD
[3.0.0]: https://github.com/Bro-Account/combinator/releases/tag/v3.0.0
