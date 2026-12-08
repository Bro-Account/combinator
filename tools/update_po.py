"""Keep gettext .po catalogs in sync with the _() calls in the source.

Usage:
    python tools/update_po.py            # add missing msgids, drop obsolete ones
    python tools/update_po.py --check    # fail if a catalog is out of date

``--check`` also verifies that every message is translated and that the
compiled .mo file matches its .po file exactly, so it is suitable for CI.
"""

from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compile_po import build_mo, parse_po  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "combinator"
LOCALES = SOURCE / "locales"

DEFAULT_HEADER = (
    "Project-Id-Version: Combinator\n"
    "MIME-Version: 1.0\n"
    "Content-Type: text/plain; charset=UTF-8\n"
    "Content-Transfer-Encoding: 8bit\n"
)


def extract_msgids(source: Path = SOURCE) -> set[str]:
    """Return every constant string passed to ``_()``."""
    msgids: set[str] = set()
    for path in sorted(source.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "_"
                and len(node.args) == 1
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                msgids.add(node.args[0].value)
    return msgids


def _escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\t", "\\t")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
    )


def _field(keyword: str, text: str) -> list[str]:
    if "\n" not in text:
        return [f'{keyword} "{_escape(text)}"']

    pieces = text.split("\n")
    lines = [f'{keyword} ""']
    for index, piece in enumerate(pieces):
        if index == len(pieces) - 1 and piece == "":
            continue
        suffix = "\\n" if index < len(pieces) - 1 else ""
        lines.append(f'"{_escape(piece)}{suffix}"')
    return lines


def render(entries: dict[str, str]) -> str:
    """Serialize a catalog back into .po text."""
    lines = _field("msgid", "")
    lines += _field("msgstr", entries.get("", DEFAULT_HEADER))
    lines.append("")
    for msgid in sorted(key for key in entries if key):
        lines += _field("msgid", msgid)
        lines += _field("msgstr", entries[msgid])
        lines.append("")
    return "\n".join(lines)


def _report(path: Path, missing, obsolete, untranslated, stale_mo) -> None:
    print(f"{path}:")
    for msgid in missing:
        print(f"  missing from catalog: {msgid!r}")
    for msgid in obsolete:
        print(f"  no longer in source:  {msgid!r}")
    for msgid in untranslated:
        print(f"  untranslated:         {msgid!r}")
    if stale_mo:
        print("  compiled .mo is missing or out of date")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="only report problems and exit non-zero if any are found",
    )
    args = parser.parse_args(argv)

    msgids = extract_msgids()
    failed = False

    for po_path in sorted(LOCALES.glob("*/LC_MESSAGES/*.po")):
        existing = parse_po(po_path.read_text(encoding="utf-8"))
        missing = sorted(msgids - existing.keys())
        obsolete = sorted(key for key in existing if key and key not in msgids)
        untranslated = sorted(
            key for key in msgids if key in existing and not existing[key]
        )

        entries = {"": existing.get("", DEFAULT_HEADER)}
        for msgid in sorted(msgids):
            entries[msgid] = existing.get(msgid, "")

        stale_mo = False
        mo_path = po_path.with_suffix(".mo")
        try:
            stale_mo = mo_path.read_bytes() != build_mo(entries)
        except OSError:
            stale_mo = True

        if args.check:
            if missing or obsolete or untranslated or stale_mo:
                failed = True
                _report(
                    po_path, missing, obsolete, untranslated, stale_mo
                )
        else:
            po_path.write_text(render(entries), encoding="utf-8")
            _report(po_path, missing, obsolete, untranslated, stale_mo)
            print("  catalog updated; compile it and fill in new translations")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
