# Code conventions

## Python

- **COD-1** Each module MUST start with `from __future__ import annotations`.
  Types use lower case generics (`list[str]`) and `X | None`.
- **COD-2** Imports across packages MUST be absolute. A relative import with
  one dot inside a package is fine.
- **COD-3** Every public function MUST have type annotations.
- **COD-4** A fixed vocabulary MUST be a `StrEnum`, not loose strings.
- **COD-5** A number or a text with a meaning MUST be a named constant at the
  top of its module, with a comment when the value was chosen for a reason.

## Comments and docstrings

- **COD-10** A module docstring MUST say what the module owns and what it
  does not do.
- **COD-11** A comment MUST explain why, not what. Where a decision looks
  arbitrary, the comment names the alternative and why it lost.
- **COD-12** A comment that rests on the measured behaviour of an external
  program MUST name the version that was measured.

## Logging

- **COD-20** Logging MUST use `logging` of the standard library, with one
  logger per module (`logging.getLogger(__name__)`).
- **COD-21** Logging MUST be silent by default and go to stderr. `--verbose`
  on the root command turns it on.
- **COD-22** Logging MUST be configured in the root callback
  (`stdkit.cli.root_app` does this), never at import.
- **COD-23** A log message is for the developer. What the user has to know
  MUST go through the console (`CLI-31`), not through a log.

## Version control

- **COD-30** An agent MUST NOT commit or push unless the user asks.
- **COD-31** Files that are generated and shipped (an example config, built
  front end files) MUST be committed together with the change that makes them
  different.
