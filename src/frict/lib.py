import sys
from collections.abc import Generator
from contextlib import contextmanager
from typing import Protocol, TextIO


class _FramePrinter(Protocol):
    def __call__(
        self,
        *obj: object,
        sep: str | None = "",
        end: str | None = "\n",
        file: TextIO | None = None,
        flush: bool = False,
    ) -> None: ...


@contextmanager
def frict(
    *, file: TextIO | None = None, overwrite: bool | None = True
) -> Generator[_FramePrinter, None, None]:
    """Yield a print-like callable that replaces its previous frame.

    Use overwrite=False for plain output, or None to redraw only on a TTY.
    If no output stream is set, each call uses the current sys.stdout.
    """
    default_file = file
    # Keep stream references so their identities cannot be reused between calls.
    previous_frames: dict[int, tuple[TextIO, int, bool]] = {}

    def _frict(
        *obj: object,
        sep: str | None = "",
        end: str | None = "\n",
        file: TextIO | None = None,
        flush: bool = False,
    ) -> None:
        if sep is not None and not isinstance(sep, str):
            raise TypeError("sep must be a string or None")
        if end is not None and not isinstance(end, str):
            raise TypeError("end must be a string or None")

        # Render before touching the stream: __str__ can fail or have side effects.
        separator = " " if sep is None else sep
        ending = "\n" if end is None else end
        frame = separator.join(map(str, obj)) + ending

        stream = file if file is not None else default_file
        if stream is None:
            stream = sys.stdout

        redraw = overwrite
        if redraw is None:
            isatty = getattr(stream, "isatty", None)
            redraw = callable(isatty) and isatty()

        key = id(stream)
        # If a write fails after moving the cursor, don't reuse stale geometry.
        previous = previous_frames.pop(key, None)
        prefix = ""
        if redraw and previous is not None:
            _, lines, at_line_start = previous
            if not at_line_start:
                prefix += "\r"
            if lines:
                prefix += f"\033[{lines}A"
            prefix += "\033[J"

        stream.write(prefix + frame)
        if flush:
            stream.flush()
        if redraw and frame:
            previous_frames[key] = (
                stream,
                frame.count("\n"),
                frame.endswith(("\n", "\r")),
            )

    yield _frict
