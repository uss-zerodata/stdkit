"""The two consoles: stdout for results, stderr for everything else. Holds no logic."""

from __future__ import annotations

import getpass
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager

from rich.console import Console
from rich.markup import escape as _escape
from rich.measure import Measurement
from rich.table import Table

from .errors import ToolError

# Wide enough for any real row. A table on a pipe is measured against this, not against
# the 80 columns that Rich assumes there (rich 15).
_TABLE_WIDTH = 10_000

# emoji=False: Rich turns `:bug:` in a path or a commit subject into an emoji, also with
# markup=False (rich 15).
out = Console(highlight=False, emoji=False)
err = Console(stderr=True, highlight=False, emoji=False)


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
    """One line of result on stdout, exactly as given: never wrapped, never read as markup.

    It bypasses Rich's rendering, which expands tabs and drops a carriage return even with
    markup=False (rich 15): a value that a script reads (a secret, JSON) must arrive whole.
    """
    stream = out.file
    stream.write(f"{text}\n")
    stream.flush()


def stdin_is_terminal() -> bool:
    """Whether a question can be asked. A command that asks on its own (not through
    confirm, ask_hidden or choose) checks this, so that `invoke(..., terminal=True)` drives it.
    """
    return _stdin_is_terminal()


def _stdin_is_terminal() -> bool:  # kept: tools of stdkit < 0.4 call it
    return sys.stdin.isatty()


def _refuse_without_terminal(question: str, hint: str) -> None:
    """A question with no terminal ends the command with exit code 2 (CLI-51)."""
    if not stdin_is_terminal():
        error = ToolError(f"{question} Stdin is no terminal, so nothing was done.")
        error.exit_code = 2
        error.hint = hint
        raise error


def _read_line() -> str:
    try:
        return sys.stdin.readline()
    except EOFError:
        return ""


def confirm(question: str, *, yes: bool = False, option: str = "--yes") -> bool:
    """Ask on stderr. The safe answer is the default (UI-2).

    `yes` is the value of the option that skips the question (CLI-50). With no terminal
    the command fails and names that option (CLI-51). The caller ends the command on False.
    """
    if yes:
        return True
    _refuse_without_terminal(question, f"Pass {option} to go on.")
    err.print(f"{question} [y/N] ", markup=False, soft_wrap=True, end="")
    return _read_line().strip().lower() in ("y", "yes")


def ask_hidden(question: str, *, source: str) -> str:
    """Ask for a value that the screen must not show: a key, a token, a password.

    `source` names the other way to give the value (an argument, stdin), for the hint
    when stdin is no terminal (CLI-51). On a real terminal the answer is read from the
    terminal with echo off; `invoke(..., terminal=True)` feeds it through `input`.
    """
    _refuse_without_terminal(question, f"Give the value {source}.")
    err.print(f"{question} ", markup=False, soft_wrap=True, end="")
    if sys.stdin.isatty():
        # getpass reads /dev/tty, not stdin: that keeps the value off the screen.
        return getpass.getpass("", stream=sys.stderr)
    answer = _read_line().rstrip("\n")
    err.print()
    return answer


def choose(question: str, options: Sequence[str], *, option: str) -> int | None:
    """Ask for one item of a numbered list on stderr. Returns its index, None for no answer.

    No answer is the safe one (UI-2): the caller ends the command and says that nothing
    changed (CLI-52). `option` names the argument that gives the choice without a question
    (CLI-51). An answer that is no number of the list is an error with exit code 2.
    """
    _refuse_without_terminal(question, f"Pass {option} to choose.")
    err.print(question, markup=False, soft_wrap=True)
    for number, text in enumerate(options, start=1):
        err.print(f"  {number}) {text}", markup=False, soft_wrap=True)
    err.print(f"Number [1-{len(options)}], empty to cancel: ", markup=False, end="")
    answer = _read_line().strip()
    if not answer:
        return None
    if not answer.isdigit() or not 1 <= int(answer) <= len(options):
        error = ToolError(f"Choosing failed: {answer} is not one of 1-{len(options)}.")
        error.exit_code = 2
        raise error
    return int(answer) - 1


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
