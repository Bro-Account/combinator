# Combinator

[![tests](https://github.com/Bro-Account/combinator/actions/workflows/tests.yml/badge.svg)](https://github.com/Bro-Account/combinator/actions/workflows/tests.yml)

Combinator generates lists of arrangements (permutations/variations) and
selections (combinations) of a set of elements, with or without repetition, and
builds the Cartesian product of two lists.

This is the Python port of the original Java application (written 2008-2011,
published on SourceForge). The historical Java releases are mirrored in
[`archive/`](archive/).

**Status:** engine, command-line interface and Tkinter GUI are ported and
tested. The interface is English-first; German is bundled as the first
translation.

## Screenshots

![Combinator main window](docs/screenshots/main-en.png)

| German UI | Solution preview |
|-----------|------------------|
| ![Main window in German](docs/screenshots/main-de.png) | ![Solution preview](docs/screenshots/preview.png) |

| Cartesian product | Multi-character input |
|-------------------|-----------------------|
| ![Cartesian product dialog](docs/screenshots/cartesian.png) | ![Multi input dialog](docs/screenshots/multi-input.png) |

## Requirements

Python 3.11 or newer. No runtime dependencies.

## Quick start

Run directly from the repository root - no installation needed:

```console
python -m combinator arrange -e a -e b -e c --min 2 --max 3
python -m combinator choose --repeat -e a -e b --max 3
python -m combinator cartesian left.txt right.txt -o product.txt
python -m combinator arrange -f elements.txt --count-only
```

Or install it and use the `combinator` command:

```console
python -m pip install -e .
combinator --help
```

## GUI

```console
python -m combinator gui
python -m combinator --lang de gui
```

Other ways to start it:

| Command | Use |
|---------|-----|
| `python gui.py` | From the repository root; also works with an IDE Run button |
| `python -m combinator.gui` | Module launcher |
| `pythonw gui.py` | Windows, without a console window |
| `combinator-gui` | After `pip install -e .` (windowed launcher on Windows) |

The English interface is the source language. German is bundled as the first
translation; the catalogs live in `combinator/locales/`. `COMBINATOR_LANG` can
also select the language. The GUI covers the same modes as the CLI plus the
Cartesian-product dialog, the multi-character input helper, and a preview of
the first 1000 solutions.

## Commands

| Command | Meaning | Old Java mode |
|---------|---------|---------------|
| `arrange` | Ordered arrangements - the order matters | `varnorep` |
| `arrange --repeat` | Ordered arrangements, elements may repeat | `varrep` |
| `choose` | Unordered selections - the order does not matter | `selnorep` |
| `choose --repeat` | Unordered selections, elements may repeat | `selrep` |
| `cartesian LEFT RIGHT` | Cartesian product of two element lists | `cartes` |

## Common options

| Option | Purpose |
|--------|---------|
| `-e/--element TEXT` | Add an element (repeatable) |
| `-f/--file FILE` | Read elements from a file, one per line (`-` = stdin, repeatable) |
| `-m/--multi TEXT` | Add every character of `TEXT` as its own element |
| `--min N` / `--max N` | Solution length range (inclusive) |
| `--before`, `--between`, `--after` | Text around and between elements (default: newline after each solution) |
| `-o/--output FILE` | Write to a file instead of stdout (`-` = stdout) |
| `--force` | Overwrite an existing output file |
| `--count-only` | Show the solution count and exact estimated output size |

Notes:

- With `--repeat`, `--max` is required - this prevents accidentally asking for
  an astronomically large output.
- Without repetition, `--max` defaults to the number of elements.
- Output is UTF-8. The size estimate is the exact number of UTF-8 bytes the
  generated output will occupy, without generating it.
- `[CR]`, `[LF]` and `[TAB]` in separator texts are expanded to the
  corresponding control characters.
- Empty lines in element files are skipped.

## Development

Run the test suite (standard library only):

```console
python -m unittest -v
```

Check that the translation catalogs are in sync with the source (CI runs this
too):

```console
python tools/update_po.py --check
```

After adding new `_()` strings, update and compile the catalogs:

```console
python tools/update_po.py
# fill in the new msgstr entries in combinator/locales/*/LC_MESSAGES/*.po
python tools/compile_po.py combinator/locales/de/LC_MESSAGES/combinator.po
```

Regenerate the README screenshots (Windows, needs `pip install -e .[dev]` for
Pillow):

```console
python tools/screenshots.py
```

## License

GNU General Public License v3.0 - see [LICENSE](LICENSE).
