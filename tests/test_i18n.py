import unittest

from combinator import i18n
from combinator.i18n import _


class I18nTests(unittest.TestCase):
    def tearDown(self):
        i18n.setup("en")

    def test_english_is_the_source_language(self):
        i18n.setup("en")
        self.assertEqual(_("Generate"), "Generate")

    def test_german_catalog_is_loaded(self):
        i18n.setup("de")
        self.assertEqual(_("Generate"), "Erzeugen")
        self.assertEqual(_("Elements"), "Elemente")
        self.assertEqual(_("Browse…"), "Durchsuchen…")

    def test_unknown_language_falls_back_to_english(self):
        i18n.setup("xx")
        self.assertEqual(_("Generate"), "Generate")

    def test_german_catalog_exists(self):
        catalog = i18n.LOCALEDIR / "de" / "LC_MESSAGES" / "combinator.mo"
        self.assertTrue(catalog.is_file())


if __name__ == "__main__":
    unittest.main()
