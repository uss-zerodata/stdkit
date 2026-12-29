"""The two consoles: stdout for results, stderr for everything else. Holds no logic."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from contextlib import contextmanager

from rich.console import Console
from rich.markup import escape as _escape
from rich.measure import Measurement
from rich.table import Table

from .errors import ToolError

# Wide enough for any real row. A table on a pipe is measured against this, not against
# the 80 columns that Rich assumes there (rich 15).
_TABLE_WIDTH = 10_000

out = Console(highlight=False)
err = Console(stderr=True, highlight=False)


def escape(text: object) -> str:
    """Make data safe for Rich markup. A `[` in a path is markup to Rich."""
    return _escape(str(text))


def error(message: str) -> None:
    err.print(f"error: {message}", markup=False, soft_wrap=True)


def warning(message: str) -> None:
    err.print(f"warning: {message}", markup=False, soft_wrap=True)


def hint(message: str) -> None:
    err.print(f"hint: {message}", markup=False, soft_wrap=True)


def info(message: str) -> None:
    """One line on stderr that is neither a warning nor an error (CLI-35)."""
    err.print(message, markup=False, soft_wrap=True)


def line(text: object) -> None:
    """One line of result on stdout, never wrapped and never read as markup."""
    out.print(str(text), markup=False, soft_wrap=True)


def _stdin_is_terminal() -> bool:
    return sys.stdin.isatty()


def confirm(question: str, *, yes: bool = False, option: str = "--yes") -> bool:
    """Ask on stderr. The safe answer is the default (UI-2).

    `yes` is the value of the option that skips the question (CLI-50). With no terminal
    the command fails and names that option (CLI-51). The caller ends the command on False.
    """
    if yes:
        return True
    if not _stdin_is_terminal():
        error = ToolError(f"{question} Stdin is no terminal, so nothing was done.")
        error.exit_code = 2
        error.hint = f"Pass {option} to go on."
        raise error
    err.print(f"{question} [y/N] ", markup=False, soft_wrap=True, end="")
    try:
        answer = sys.stdin.readline()
    except EOFError:
        answer = ""
    return answer.strip().lower() in ("y", "yes")


@contextmanager
def status(text: str) -> Iterator[None]:
    """Show that an action runs (UI-4): a spinner on a terminal, nothing on a pipe."""
    if err.is_terminal:
        with err.status(escape(text)):
            yield
    else:
        yield


def table(rows: Table) -> None:
    """Print a table on stdout. On a pipe it is as wide as its data, so no cell is cut."""
    if out.is_terminal:
        out.print(rows)
        return
    wide = out.options.update(max_width=_TABLE_WIDTH)
    rows.width = Measurement.get(out, wide, rows).maximum
    out.print(rows, crop=False, soft_wrap=True)
