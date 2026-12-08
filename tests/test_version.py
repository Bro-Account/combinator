import tomllib
import unittest
from pathlib import Path

from combinator import __version__

ROOT = Path(__file__).resolve().parent.parent


class VersionTests(unittest.TestCase):
    def test_package_and_project_versions_match(self):
        project = tomllib.loads(
            (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        )
        self.assertEqual(__version__, project["project"]["version"])


if __name__ == "__main__":
    unittest.main()
