"""Translation support.

English is the source language: the msgids in the code are English. German is
the first bundled translation. The GUI is the translated surface for now.
"""

from __future__ import annotations

import gettext
from pathlib import Path

DOMAIN = "combinator"
LOCALEDIR = Path(__file__).with_name("locales")

_translation: gettext.NullTranslations = gettext.NullTranslations()


def setup(language: str | None = None) -> None:
    """Select the UI language.

    ``None`` falls back to the ``COMBINATOR_LANG`` environment variable and then
    to English. Unknown languages fall back to English.
    """
    global _translation

    if language is None:
        import os

        language = os.environ.get("COMBINATOR_LANG")

    if not language or language.lower().split("_")[0].split("-")[0] == "en":
        _translation = gettext.NullTranslations()
        return

    _translation = gettext.translation(
        DOMAIN, localedir=LOCALEDIR, languages=[language], fallback=True
    )


def _(message: str) -> str:
    """Translate a message."""
    return _translation.gettext(message)


def ngettext(singular: str, plural: str, n: int) -> str:
    """Translate a message with a plural form."""
    return _translation.ngettext(singular, plural, n)
