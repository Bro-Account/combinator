import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from combinator.cli import main


class CliTestCase(unittest.TestCase):
    def run_cli(self, *argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(list(argv))
        return code, stdout.getvalue(), stderr.getvalue()


class GenerationTests(CliTestCase):
    def test_arrange(self):
        code, out, err = self.run_cli("arrange", "-e", "a", "-e", "b", "--max", "2")
        self.assertEqual(code, 0)
        self.assertEqual(out, "a\nb\nab\nba\n")
        self.assertEqual(err, "")

    def test_choose_repeat(self):
        code, out, _ = self.run_cli(
            "choose", "--repeat", "-e", "a", "-e", "b", "--max", "2"
        )
        self.assertEqual(code, 0)
        self.assertEqual(out, "a\nb\naa\nab\nbb\n")

    def test_cartesian(self):
        with tempfile.TemporaryDirectory() as tmp:
            left = Path(tmp, "left.txt")
            right = Path(tmp, "right.txt")
            left.write_text("1\n2\n", encoding="utf-8")
            right.write_text("x\ny\n", encoding="utf-8")
            code, out, _ = self.run_cli("cartesian", str(left), str(right))
        self.assertEqual(code, 0)
        self.assertEqual(out, "1x\n1y\n2x\n2y\n")

    def test_sources_are_combined_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            elements = Path(tmp, "elements.txt")
            elements.write_text("x\n\ny\n", encoding="utf-8")
            code, out, _ = self.run_cli(
                "arrange",
                "-e",
                "a",
                "-m",
                "bc",
                "-f",
                str(elements),
                "--max",
                "1",
            )
        self.assertEqual(code, 0)
        self.assertEqual(out, "a\nb\nc\nx\ny\n")

    def test_elements_from_stdin(self):
        with patch("sys.stdin", io.StringIO("a\nb\n")):
            code, out, _ = self.run_cli("arrange", "-f", "-", "--max", "1")
        self.assertEqual(code, 0)
        self.assertEqual(out, "a\nb\n")

    def test_separators(self):
        code, out, _ = self.run_cli(
            "arrange",
            "-e",
            "a",
            "-e",
            "b",
            "--min",
            "2",
            "--max",
            "2",
            "--before",
            "<",
            "--between",
            ",",
            "--after",
            ">\n",
        )
        self.assertEqual(code, 0)
        self.assertEqual(out, "<a,b>\n<b,a>\n")

    def test_separator_placeholders(self):
        code, out, _ = self.run_cli(
            "arrange",
            "-e",
            "a",
            "--max",
            "1",
            "--before",
            "[TAB]",
            "--after",
            "[CR][LF]",
        )
        self.assertEqual(code, 0)
        self.assertEqual(out, "\ta\r\n")

    def test_count_only(self):
        code, out, _ = self.run_cli(
            "arrange", "-e", "a", "-e", "b", "-e", "c", "--min", "2", "--max", "3", "--count-only"
        )
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("12 solutions, estimated size "))


class OutputFileTests(CliTestCase):
    def test_writes_file_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "out.txt")
            code, _, _ = self.run_cli(
                "arrange", "-e", "a", "-e", "b", "--max", "2", "-o", str(target)
            )
            self.assertEqual(code, 0)
            self.assertEqual(target.read_bytes(), b"a\nb\nab\nba\n")

            code, _, err = self.run_cli(
                "arrange", "-e", "a", "-e", "b", "--max", "1", "-o", str(target)
            )
            self.assertEqual(code, 1)
            self.assertIn("already exists", err)
            self.assertEqual(target.read_bytes(), b"a\nb\nab\nba\n")

            code, _, _ = self.run_cli(
                "arrange",
                "-e",
                "a",
                "-e",
                "b",
                "--max",
                "1",
                "-o",
                str(target),
                "--force",
            )
            self.assertEqual(code, 0)
            self.assertEqual(target.read_bytes(), b"a\nb\n")


class ErrorTests(CliTestCase):
    def assert_usage_error(self, *argv):
        with self.assertRaises(SystemExit) as raised:
            self.run_cli(*argv)
        self.assertEqual(raised.exception.code, 2)

    def test_no_elements(self):
        self.assert_usage_error("arrange")

    def test_repeat_requires_max(self):
        self.assert_usage_error("arrange", "--repeat", "-e", "a")

    def test_max_too_large_without_repeat(self):
        self.assert_usage_error("arrange", "-e", "a", "--max", "2")

    def test_missing_input_file(self):
        self.assert_usage_error("arrange", "-f", "does-not-exist.txt", "--max", "1")

    def test_cartesian_rejects_two_stdin_inputs(self):
        self.assert_usage_error("cartesian", "-", "-")

    def test_version(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout), self.assertRaises(SystemExit) as raised:
            main(["--version"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn("combinator", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
