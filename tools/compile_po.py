"""Compile a gettext .po catalog into the binary .mo format.

Usage:
    python tools/compile_po.py path/to/combinator.po

The .mo file is written next to the .po file unless -o is given. This keeps the
project free of external build tools such as GNU gettext's msgfmt.
"""

from __future__ import annotations

import argparse
import ast
import io
import struct
from pathlib import Path

MAGIC = 0x950412DE


def parse_po(text: str) -> dict[str, str]:
    """Parse a minimal .po file into a msgid -> msgstr mapping."""
    entries: dict[str, str] = {}
    msgid: str | None = None
    msgstr: str | None = None
    current: str | None = None

    def store() -> None:
        if msgid is not None and msgstr is not None:
            entries[msgid] = msgstr

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("msgid "):
            store()
            msgid = _unquote(line[len("msgid ") :])
            msgstr = None
            current = "id"
        elif line.startswith("msgstr "):
            msgstr = _unquote(line[len("msgstr ") :])
            current = "str"
        elif line.startswith('"'):
            if current == "id":
                msgid = (msgid or "") + _unquote(line)
            elif current == "str":
                msgstr = (msgstr or "") + _unquote(line)
        else:
            raise ValueError(f"unsupported .po line: {raw_line!r}")
    store()
    return entries


def _unquote(part: str) -> str:
    part = part.strip()
    if not (part.startswith('"') and part.endswith('"')):
        raise ValueError(f"expected a quoted string: {part!r}")
    return ast.literal_eval(part)


def build_mo(entries: dict[str, str]) -> bytes:
    """Return *entries* encoded as a gettext .mo file."""
    buffer = io.BytesIO()
    _write_mo(entries, buffer)
    return buffer.getvalue()


def write_mo(entries: dict[str, str], path: Path) -> None:
    """Write *entries* as a gettext .mo file."""
    path.write_bytes(build_mo(entries))


def _write_mo(entries: dict[str, str], stream) -> None:
    items = sorted(entries.items(), key=lambda item: item[0].encode("utf-8"))
    count = len(items)

    keys = [key.encode("utf-8") for key, _ in items]
    values = [value.encode("utf-8") for _, value in items]

    header_size = 28
    key_table_offset = header_size
    value_table_offset = key_table_offset + 8 * count
    keys_offset = value_table_offset + 8 * count

    key_table = []
    offset = keys_offset
    for key in keys:
        key_table.append((len(key), offset))
        offset += len(key) + 1

    value_table = []
    for value in values:
        value_table.append((len(value), offset))
        offset += len(value) + 1

    stream.write(
        struct.pack(
            "<7I",
            MAGIC,
            0,
            count,
            key_table_offset,
            value_table_offset,
            0,
            0,
        )
    )
    for length, string_offset in key_table:
        stream.write(struct.pack("<2I", length, string_offset))
    for length, string_offset in value_table:
        stream.write(struct.pack("<2I", length, string_offset))
    for key in keys:
        stream.write(key + b"\0")
    for value in values:
        stream.write(value + b"\0")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("po", type=Path, help="the .po file to compile")
    parser.add_argument(
        "-o", "--output", type=Path, help="the .mo file to write"
    )
    args = parser.parse_args()

    output = args.output or args.po.with_suffix(".mo")
    entries = parse_po(args.po.read_text(encoding="utf-8"))
    write_mo(entries, output)
    print(f"compiled {len(entries)} messages into {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
