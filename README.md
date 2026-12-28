# frict

[[https://img.shields.io/github/license/conao3/python-frict]](LICENSE)
[[https://img.shields.io/github/stars/conao3/python-frict?style=flat]](https://github.com/conao3/python-frict/stargazers)

![Capture1](./.github/capture1.gif)

Rendering dynamic terminal output such as spinners, progress bars, or multi-line status panels in Python often pulls in heavy TUI frameworks or requires manual ANSI cursor math. `frict` provides a zero-dependency context manager that lets you overwrite previous terminal lines with a familiar `print`-like function. Each call clears and redraws cleanly in place, keeping CLI scripts small and readable.

## Installation

Install from PyPI:

```bash
pip install frict
```

## Usage

Wrap dynamic output in `frict.frict()` and call the yielded print function on each frame:

```python
import time
import frict

with frict.frict() as print_:
    for step in range(1, 6):
        print_(f"Processing batch {step}/5\nStatus: {'#' * step}{'.' * (5 - step)}")
        time.sleep(0.3)
```

Rendered in place on the terminal:

```text
Processing batch 5/5
Status: #####
```

Pass standard `print` keyword arguments or disable overwriting for final lines:

```python
import sys
import frict

with frict.frict() as print_:
    print_("Step 1", "running", sep=" - ", file=sys.stderr, flush=True)
    print_("Done.", overwrite=False)
```

## Capabilities

- Zero external dependencies; relies only on the Python standard library and ANSI escape sequences.
- Supports single-line and multi-line in-place terminal redraws.
- Exposes familiar parameters: `file`, `sep`, `end`, `flush`, and `overwrite`.
- Restores clean cursor placement when exiting the context manager.

## License

Licensed under the [Apache License 2.0](LICENSE). Copyright (c) conao3.
