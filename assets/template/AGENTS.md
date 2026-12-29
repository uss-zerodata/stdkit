# AGENTS.md

## What this is

`__tool__`: __description__

## Standard

Follows the tool standard __standard__.

| Rule | State | Reason |
| ---- | ----- | ------ |

## Constraints

- State what must hold in every change. Delete this line when there is a real one.

## Commands

```
__tool__ scan FOLDER [--json]
__tool__ config path|show|example|init|set
```

## Layout

```
src/__tool__/
  models.py   result types
  errors.py   __Tool__Error and its subclasses
  texts.py    the texts for the user
  config.py   Settings, table [__tool__]
  scan.py     pure logic of `scan`
  render.py   Rich output of results
  cli.py      Typer app
```

## Invariants

| What breaks without a sign             | Test                                 |
| -------------------------------------- | ------------------------------------ |
| The core imports a front end library   | `test_layers.py::test_layers`        |
| A setting becomes user-only or stops   | `test_config.py::test_settings`      |
| `uv.lock` does not fit `pyproject.toml` | `test_layers.py::test_lock_is_current` |

## Landmines

None yet.

## Decisions

- Front ends: command line only.
- The project config `__tool__.toml` is read (`CFG-20`).
