import io
import tempfile
import threading
import unittest
from pathlib import Path

from combinator.core import LinearSpec, Mode
from combinator.output import CancelledError, write_solutions, write_spec_to_file


def big_spec() -> LinearSpec:
    return LinearSpec(("a", "b", "c", "d"), Mode.ARRANGE_REPEAT, 1, 5)


class WriteSolutionsTests(unittest.TestCase):
    def test_writes_all_solutions_and_reports_progress(self):
        spec = big_spec()
        stream = io.StringIO()
        updates = []

        written = write_solutions(
            spec, stream, progress=updates.append, chunk_size=100
        )

        self.assertEqual(written, spec.solution_count())
        self.assertEqual(stream.getvalue(), "".join(spec.solutions()))
        self.assertEqual(updates[-1], written)
        self.assertTrue(all(n % 100 == 0 for n in updates[:-1]))

    def test_cancellation_stops_generation(self):
        spec = big_spec()
        cancel = threading.Event()
        stream = io.StringIO()

        with self.assertRaises(CancelledError):
            write_solutions(
                spec,
                stream,
                progress=lambda n: cancel.set(),
                cancel=cancel,
                chunk_size=1,
            )

        self.assertLess(len(stream.getvalue()), len("".join(spec.solutions())))


class WriteSpecToFileTests(unittest.TestCase):
    def test_writes_target_atomically(self):
        spec = big_spec()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "out.txt")
            written = write_spec_to_file(spec, target)

            self.assertEqual(written, spec.solution_count())
            self.assertEqual(
                target.read_text(encoding="utf-8"), "".join(spec.solutions())
            )
            self.assertEqual(list(Path(tmp).glob("*.part")), [])

    def test_cancellation_keeps_old_file_and_removes_partial(self):
        spec = big_spec()
        cancel = threading.Event()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp, "out.txt")
            target.write_text("old content", encoding="utf-8")

            with self.assertRaises(CancelledError):
                write_spec_to_file(
                    spec,
                    target,
                    progress=lambda n: cancel.set(),
                    cancel=cancel,
                )

            self.assertEqual(target.read_text(encoding="utf-8"), "old content")
            self.assertEqual(list(Path(tmp).glob("*.part")), [])


if __name__ == "__main__":
    unittest.main()
