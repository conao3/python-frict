import io
import unittest
from contextlib import redirect_stdout

from frict import frict


class TerminalBuffer(io.StringIO):
    __hash__ = None

    def isatty(self):
        return True


class FrictTest(unittest.TestCase):
    def test_default_keeps_redrawing_even_on_redirected_stdout(self):
        output = io.StringIO()
        with frict() as write, redirect_stdout(output):
            write("hello", " world")
            write("done")

        self.assertEqual(output.getvalue(), "hello world\n\x1b[1A\x1b[Jdone\n")

    def test_counts_emitted_separators_endings_and_embedded_newlines(self):
        output = io.StringIO()
        with frict(file=output) as write:
            write("one\none more", "two", sep="\n", end="\n\n")
            write("done")

        self.assertEqual(output.getvalue(), "one\none more\ntwo\n\n\x1b[4A\x1b[Jdone\n")

    def test_blank_print_with_no_arguments_is_one_line(self):
        output = io.StringIO()
        with frict(file=output) as write:
            write()
            write("done")

        self.assertEqual(output.getvalue(), "\n\x1b[1A\x1b[Jdone\n")

    def test_partial_lines_return_to_column_one(self):
        output = io.StringIO()
        with frict(file=output) as write:
            write("long frame", end="")
            write("first\nsecond", end="")
            write("done")

        self.assertEqual(
            output.getvalue(),
            "long frame\r\x1b[Jfirst\nsecond\r\x1b[1A\x1b[Jdone\n",
        )

    def test_empty_frame_clears_previous_frame_and_resets_state(self):
        output = io.StringIO()
        with frict(file=output) as write:
            write("old")
            write(end="")
            write("new")

        self.assertEqual(output.getvalue(), "old\n\x1b[1A\x1b[Jnew\n")

    def test_explicit_none_uses_builtin_print_defaults(self):
        output = io.StringIO()
        with frict(file=output) as write:
            write("one", "two", sep=None, end=None)
            write("done", file=None)

        self.assertEqual(output.getvalue(), "one two\n\x1b[1A\x1b[Jdone\n")

    def test_uses_one_string_conversion_per_argument(self):
        class Rendering:
            calls = 0

            def __str__(self):
                self.calls += 1
                return str(self.calls)

        item = Rendering()
        output = io.StringIO()
        with frict(file=output) as write:
            write(item, item, sep=":")
            write("done")

        self.assertEqual(item.calls, 2)
        self.assertEqual(output.getvalue(), "1:2\n\x1b[1A\x1b[Jdone\n")

    def test_invalid_arguments_do_not_erase_a_previous_frame(self):
        class Broken:
            def __str__(self):
                raise ValueError("cannot render")

        output = io.StringIO()
        with frict(file=output) as write:
            write("old")
            with self.assertRaisesRegex(TypeError, "sep must"):
                write("bad", sep=1)
            with self.assertRaisesRegex(TypeError, "end must"):
                write("bad", end=1)
            with self.assertRaisesRegex(ValueError, "cannot render"):
                write(Broken())
            self.assertEqual(output.getvalue(), "old\n")
            write("new")

        self.assertEqual(output.getvalue(), "old\n\x1b[1A\x1b[Jnew\n")

    def test_streams_track_frames_independently(self):
        first = TerminalBuffer()
        second = TerminalBuffer()
        with frict(file=first) as write:
            write("first\nframe")
            write("second", file=second)
            write("first update")
            write("second update", file=second)

        self.assertEqual(first.getvalue(), "first\nframe\n\x1b[2A\x1b[Jfirst update\n")
        self.assertEqual(second.getvalue(), "second\n\x1b[1A\x1b[Jsecond update\n")

    def test_contexts_do_not_share_frame_state(self):
        output = io.StringIO()
        with frict(file=output) as write:
            write("first")
        with frict(file=output) as write:
            write("second")

        self.assertEqual(output.getvalue(), "first\nsecond\n")

    def test_auto_mode_checks_each_destination(self):
        terminal = TerminalBuffer()
        log = io.StringIO()
        with frict(file=terminal, overwrite=None) as write:
            for number in range(2):
                write(number)
                write(number, file=log)

        self.assertEqual(terminal.getvalue(), "0\n\x1b[1A\x1b[J1\n")
        self.assertEqual(log.getvalue(), "0\n1\n")

    def test_auto_treats_write_only_stream_as_plain(self):
        class WriteOnly:
            def __init__(self):
                self.chunks = []

            def write(self, text):
                self.chunks.append(text)

        output = WriteOnly()
        with frict(file=output, overwrite=None) as write:
            write("first")
            write("second")
        self.assertEqual(output.chunks, ["first\n", "second\n"])

    def test_plain_mode_leaves_terminal_output_untouched(self):
        output = TerminalBuffer()
        with frict(file=output, overwrite=False) as write:
            write("one", "two", sep=":")
            write("three", end="!")
        self.assertEqual(output.getvalue(), "one:two\nthree!")

    def test_flush_applies_to_the_complete_frame(self):
        class FlushBuffer(io.StringIO):
            def __init__(self):
                super().__init__()
                self.flushed = []

            def flush(self):
                self.flushed.append(self.getvalue())

        output = FlushBuffer()
        with frict(file=output) as write:
            write("old", end="")
            write("new", end="", flush=True)

        self.assertEqual(output.flushed, ["old\r\x1b[Jnew"])


if __name__ == "__main__":
    unittest.main()
