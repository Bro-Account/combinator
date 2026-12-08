import unittest

try:
    import tkinter  # noqa: F401
except ImportError:  # pragma: no cover - depends on the Python installation
    tkinter = None


@unittest.skipIf(tkinter is None, "tkinter is not available")
class GuiImportTests(unittest.TestCase):
    def test_gui_modules_import(self):
        from combinator.gui import CombinatorApp, run
        from combinator.gui.cartesian import CartesianDialog
        from combinator.gui.multi_input import MultiInputDialog
        from combinator.gui.preview import PreviewDialog
        from combinator.gui.progress import ProgressDialog

        self.assertTrue(callable(run))
        for widget in (
            CombinatorApp,
            CartesianDialog,
            MultiInputDialog,
            PreviewDialog,
            ProgressDialog,
        ):
            self.assertTrue(widget)


if __name__ == "__main__":
    unittest.main()
