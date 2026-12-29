# Landmines

Traps that any tool can meet. Each one was measured with the version that it names.
This guide holds no rules. `stdkit` handles a trap where it can; the rest is here.
A trap of one project belongs in its `AGENTS.md`.

## Typer

- **A callback inside a function.** Under `from __future__ import annotations`, a
  callback that is named in an annotation and defined inside a function fails with
  `NameError` when the app runs. Keep such a callback at module level (typer 0.27).
- **`typer.Exit` is not `click.exceptions.Exit`.** `except click.exceptions.Exit` does
  not catch it. Use the names of `typer` (typer 0.27).
- **`typer.Exit` is a `RuntimeError`.** See `CLI-44`.
- **An app with one command and no callback collapses.** Typer then makes it one
  command, not a group, and `tool capability run` fails. `stdkit` mounts with
  `get_group`, so a mounted capability keeps its command name. For a tool of its own,
  `root_app` has a callback, so the app stays a group (typer 0.27).
- **`Typer.add_typer` takes a `callback`.** Mounting with `stdkit` already removes the
  root callback; do not add your own (`CAP-36`).
- **A usage error is a Rich box.** A missing argument prints a box wrapped at 80 columns
  on stderr, also on a pipe, and names the argument in lower case (typer 0.27). Test for
  the exit code and the name, not for the layout.

## Rich

- **A pipe has 80 columns.** On a stream that is not a terminal, Rich wraps text at 80
  and cuts table cells with `…`. Use `console.line` and `console.table` (`CLI-36`)
  (rich 15).
- **`[` is markup.** See `CLI-33`.
- **The colour mode is fixed when a `Console` is made.** A console made while stdout is
  a terminal keeps writing escape codes after stdout is replaced by a buffer: pytest's
  capture, `CliRunner`. `stdkit.testing` gives each test plain consoles; a test that makes
  a `Console` of its own passes `color_system=None`. `NO_COLOR` keeps bold (rich 15).

## Textual

- **A `?` binding is named `question_mark`.** In a test, `pilot.press("question_mark")`
  (textual 8.2). `format_key` shows it as `?`.
- **Async tests need a plugin.** `async def` tests with `run_test()` need
  `pytest-asyncio` with `asyncio_mode = "auto"`, or a wrapper with `asyncio.run`.

## uv and CI

- **`uv` takes the newest Python.** Without `.python-version`, `uv sync` chose 3.15 on a
  project with `requires-python = ">=3.13"` (uv 0.13). See `TC-6`.
- **`astral-sh/setup-uv` has no major tags.** `@v10` does not exist; `@v10.3.3` does
  (checked 2026-11). See `REL-22`.
- **`uv.lock` holds the version.** Change it with `uv version` (`REL-14`).
- **`uv lock --check` needs `--offline` in a test.** Without it the test depends on the
  network (uv 0.13).

## Starlette

- **`TestClient` warns about `httpx`.** `fastapi.testclient` gives a
  `StarletteDeprecationWarning`: it asks for `httpx2`. The tests still pass. Do not turn
  warnings into errors in a project with an API without handling this one (fastapi 0.162).

## Tests

- **`invoke` has no terminal.** `CliRunner` stdin is never a terminal, so a question
  fails as `CLI-51` wants. To test the answer, pass `terminal=True` and `input=`.
- **A command name in a message.** A message that names a command (`inventory
  add`) is wrong when the tool is mounted. Write "the add command" (`CAP-2`).

## The template

- **Placeholders.** The template uses `__tool__` and `__Tool__`, not `__name__`, so that
  `logging.getLogger(__name__)` stays as it is in a file of the template.
