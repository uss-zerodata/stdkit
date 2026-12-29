# Command line

## Shape

- **CLI-1** Each capability MUST have one Typer app, named `app`, in `cli.py`.
- **CLI-2** A command SHOULD be an action and have a verb as its name
  (`build`, `scan`, `export`). A group SHOULD be the thing that its commands
  act on (`config show`, `report export`).
- **CLI-3** The same action SHOULD have the same name in every tool:

| Verb               | Meaning                                        |
| ------------------ | ---------------------------------------------- |
| `list`             | Print the items, one per line or as a table.   |
| `show`             | Print one item in full.                        |
| `add`, `remove`    | Put an item into a collection, or take it out. |
| `delete`           | Destroy something that exists apart from a list. |
| `set`              | Change one value.                              |
| `init`             | Create the files that the tool needs, once.    |
| `run`              | Do the main work of the group.                 |
| `check`            | Examine and report. Change nothing.            |
| `update`           | Fetch newer data.                              |
| `export`, `import` | Write to, or read from, another format.        |
| `edit`             | Open for change by the user.                   |
| `serve`            | Start a server and stay in the foreground.     |

- **CLI-4** The command tree MUST stay stable. It is listed in the
  `AGENTS.md` of the project, and a change of it is a decision, not a side
  effect.

## Help

- **CLI-10** `-h` and `--help` MUST both work, on every command and group.
- **CLI-11** A group that is called with no command MUST show its help.
- **CLI-12** A command that needs arguments and is called with none MUST show
  its help.
- **CLI-13** A command that is called with some of its arguments missing MUST
  name the missing one and point to `--help`. It does not print a traceback.
- **CLI-14** The help text of a command MUST start with one sentence that
  says what the command does. Each option has a help text.

## Options

- **CLI-20** Options and arguments MUST be declared with `Annotated[...]`.
- **CLI-21** An option name MUST be lower case with hyphens. A boolean has
  both forms (`--pdf/--no-pdf`) unless its default is off and stays off.
- **CLI-22** An option that several commands share MUST be defined once as an
  `Annotated` alias. Its default comes from the option type of the core, so
  that the command line and the library cannot disagree.
- **CLI-23** These names SHOULD be used for these meanings, and for no other:

| Option             | Meaning                                  |
| ------------------ | ---------------------------------------- |
| `--version`        | Print the version and stop. Root only.   |
| `--verbose`, `-v`  | Show log messages on stderr. Root only.  |
| `--output`, `-o`   | Where the result is written.             |
| `--force`          | Go on although a check refuses. A question is answered with `--yes`. |
| `--yes`, `-y`      | Do not ask for confirmation.             |
| `--dry-run`        | Show what would be done. Change nothing. |
| `--json`           | Print the result as JSON.                |
| `--host`, `--port` | Where a server listens.                  |

- **CLI-24** The value of a setting MUST be found in this order: command line
  option, project config, user config, default (see `configuration.md`).

## Output

- **CLI-30** stdout MUST carry results only. stderr carries everything else:
  progress, warnings, errors, hints and prompts.
- **CLI-31** All output MUST go through the two consoles of
  `stdkit.console`. No module calls `print` or creates a `Console`.
- **CLI-32** A stream that is not a terminal MUST get plain text: no colour and
  no progress display.
- **CLI-33** Data MUST be escaped before it reaches Rich
  (`stdkit.console.escape`). A `[` in a path or an address is markup to Rich.
- **CLI-34** A command with `--json` MUST print one JSON document to stdout
  and nothing else there. The document is built from the result objects that
  the text rendering reads, before any filter that is only for display.
- **CLI-35** A command that succeeds and has no result SHOULD print nothing to
  stdout. One line on stderr that states what was done is enough.
- **CLI-36** Text on a stream that is not a terminal SHOULD NOT be wrapped or
  cut. A value that a pipe receives in two parts cannot be read by a program.
  Rich assumes 80 columns there, so use `stdkit.console.line` and
  `stdkit.console.table`, not `out.print`.

## Errors and exit codes

- **CLI-40** The core MUST raise a subclass of `<Capability>Error`, which is a
  subclass of `stdkit.errors.ToolError`. The message is one that a user can
  act on. The core does not call `typer.Exit` or `sys.exit`.
- **CLI-41** The command boundary MUST catch `ToolError`, print the message to
  stderr and exit with a code that is not zero (`stdkit.cli.root_app`
  installs this boundary). The user sees no traceback for a failure that was
  foreseen.
- **CLI-42** Exit codes MUST have these meanings:

| Code | Meaning                                           |
| ---- | ------------------------------------------------- |
| 0    | Success.                                          |
| 1    | The command failed, or a `check` found something. |
| 2    | The command line was wrong.                       |
| 130  | The user interrupted the command.                 |

  A `check` that found something shows its result first, also with `--json`, and
  then ends with `raise typer.Exit(1)`. It is no `ToolError`.

- **CLI-43** An interruption with `Ctrl+C` MUST end the command without a
  traceback.
- **CLI-44** A handler for `Exception` MUST re-raise `typer.Exit` first.
  `typer.Exit` is a `RuntimeError`, and the exit code is lost otherwise.
- **CLI-45** `assert` MUST NOT be used to validate input at run time.

## Questions to the user

- **CLI-50** An action that destroys or overwrites data MUST ask for
  confirmation, and `--yes` MUST skip the question.
- **CLI-51** A command MUST NOT wait for input when stdin is not a terminal.
  Where it would ask, it fails with exit code 2 and names the option that gives
  the answer. `stdkit.console.confirm`, `ask_hidden` and `choose` implement this and `CLI-50`.
- **CLI-52** A question that the user answers with no MUST end the command with
  exit code 0 and one line on stderr that states that nothing changed.

## Commands that every host has

- **CLI-60** A host MUST offer the `config` group of `stdkit`
  (see `configuration.md`):

| Command                    | Does                                                                             |
| -------------------------- | -------------------------------------------------------------------------------- |
| `config path`              | Print the path of the user config file.                                          |
| `config show`              | Print the settings in effect, with the source of each value. Secrets are hidden. |
| `config example`           | Print an example file for all installed capabilities.                            |
| `config init`              | Write the example file, when no file exists.                                     |
| `config set <key> <value>` | Change one value in the user config file.                                        |
