"""Convenience launcher for the GUI.

Select this file in an IDE and press Run, or use one of:

    python gui.py
    pythonw gui.py        (Windows, without a console window)
    python -m combinator gui
"""

from combinator.gui import run

if __name__ == "__main__":
    raise SystemExit(run())
