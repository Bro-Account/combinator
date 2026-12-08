import unittest

from combinator.core import (
    CartesianSpec,
    InvalidSpecError,
    LinearSpec,
    Mode,
    Separators,
    count_for_length,
    format_count,
    format_size,
)


class CountForLengthTests(unittest.TestCase):
    def test_arrangements_without_repetition(self):
        self.assertEqual(count_for_length(3, 2, Mode.ARRANGE), 6)

    def test_arrangements_with_repetition(self):
        self.assertEqual(count_for_length(3, 2, Mode.ARRANGE_REPEAT), 9)

    def test_selections_without_repetition(self):
        self.assertEqual(count_for_length(3, 2, Mode.CHOOSE), 3)

    def test_selections_with_repetition(self):
        self.assertEqual(count_for_length(3, 2, Mode.CHOOSE_REPEAT), 6)


class LinearSpecTests(unittest.TestCase):
    def test_solution_count_sums_all_lengths(self):
        self.assertEqual(
            LinearSpec(("a", "b", "c"), Mode.ARRANGE, 1, 3).solution_count(), 15
        )
        self.assertEqual(
            LinearSpec(("a", "b", "c"), Mode.ARRANGE_REPEAT, 1, 3).solution_count(),
            39,
        )
        self.assertEqual(
            LinearSpec(("a", "b", "c"), Mode.CHOOSE, 1, 3).solution_count(), 7
        )
        self.assertEqual(
            LinearSpec(("a", "b", "c"), Mode.CHOOSE_REPEAT, 1, 3).solution_count(),
            19,
        )

    def test_arrange_output(self):
        spec = LinearSpec(("a", "b"), Mode.ARRANGE, 1, 2)
        self.assertEqual(list(spec.solutions()), ["a\n", "b\n", "ab\n", "ba\n"])

    def test_arrange_repeat_output(self):
        spec = LinearSpec(("a", "b"), Mode.ARRANGE_REPEAT, 1, 2)
        self.assertEqual(
            list(spec.solutions()),
            ["a\n", "b\n", "aa\n", "ab\n", "ba\n", "bb\n"],
        )

    def test_choose_output(self):
        spec = LinearSpec(("a", "b"), Mode.CHOOSE, 1, 2)
        self.assertEqual(list(spec.solutions()), ["a\n", "b\n", "ab\n"])

    def test_choose_repeat_output(self):
        spec = LinearSpec(("a", "b"), Mode.CHOOSE_REPEAT, 1, 2)
        self.assertEqual(list(spec.solutions()), ["a\n", "b\n", "aa\n", "ab\n", "bb\n"])

    def test_separators(self):
        spec = LinearSpec(
            ("a", "b"),
            Mode.ARRANGE,
            1,
            2,
            Separators(before="<", between=",", after=">\n"),
        )
        self.assertEqual(
            list(spec.solutions()), ["<a>\n", "<b>\n", "<a,b>\n", "<b,a>\n"]
        )

    def test_estimated_size_matches_generated_output(self):
        element_sets = (("a", "bb", "ccc"), ("ä", "öü"))
        for mode in Mode:
            for elements in element_sets:
                count = len(elements)
                for minimum, maximum in ((1, count), (2, count)):
                    with self.subTest(
                        mode=mode, elements=elements, minimum=minimum, maximum=maximum
                    ):
                        spec = LinearSpec(
                            elements,
                            mode,
                            minimum,
                            maximum,
                            Separators("<", "|", ">\n"),
                        )
                        actual = sum(
                            len(solution.encode("utf-8"))
                            for solution in spec.solutions()
                        )
                        self.assertEqual(spec.estimated_output_bytes(), actual)

    def test_validation(self):
        with self.assertRaises(InvalidSpecError):
            LinearSpec(())
        with self.assertRaises(InvalidSpecError):
            LinearSpec(("a",), min_length=0, max_length=1)
        with self.assertRaises(InvalidSpecError):
            LinearSpec(("a",), min_length=2, max_length=1)
        with self.assertRaises(InvalidSpecError):
            LinearSpec(("a", "b"), min_length=1, max_length=3)

    def test_separators_from_text_expands_placeholders(self):
        separators = Separators.from_text("[TAB]", "[CR][LF]", "[LF]")
        self.assertEqual(separators.before, "\t")
        self.assertEqual(separators.between, "\r\n")
        self.assertEqual(separators.after, "\n")


class CartesianSpecTests(unittest.TestCase):
    def test_output(self):
        spec = CartesianSpec(("1", "2"), ("x", "y"))
        self.assertEqual(spec.solution_count(), 4)
        self.assertEqual(
            list(spec.solutions()), ["1x\n", "1y\n", "2x\n", "2y\n"]
        )

    def test_estimated_size_matches_generated_output(self):
        spec = CartesianSpec(
            ("ä", "b"), ("x", "yy"), Separators("[", ";", "]\n")
        )
        actual = sum(
            len(solution.encode("utf-8")) for solution in spec.solutions()
        )
        self.assertEqual(spec.estimated_output_bytes(), actual)

    def test_validation(self):
        with self.assertRaises(InvalidSpecError):
            CartesianSpec((), ("a",))
        with self.assertRaises(InvalidSpecError):
            CartesianSpec(("a",), ())


class FormattingTests(unittest.TestCase):
    def test_format_count(self):
        self.assertEqual(format_count(0), "0")
        self.assertEqual(format_count(1234567), "1,234,567")

    def test_format_size(self):
        self.assertEqual(format_size(0), "0 B")
        self.assertEqual(format_size(1023), "1023 B")
        self.assertEqual(format_size(1024), "1.00 KiB")
        self.assertEqual(format_size(1536), "1.50 KiB")
        self.assertEqual(format_size(1024**2), "1.00 MiB")
        self.assertEqual(format_size(1024**6), "1.00 EiB")

    def test_format_size_rejects_negative(self):
        with self.assertRaises(ValueError):
            format_size(-1)


if __name__ == "__main__":
    unittest.main()
