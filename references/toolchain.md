# Toolchain

One tool or library does each job. The list is strict so that every project
has the same commands, the same files and the same dependencies.

## Tools

- **TC-1** `uv` MUST be used for the environment, the dependencies, the build
  and every run. Bare `python`, `python3` and `pip` are not used.
- **TC-2** The layout MUST be `src/<package>/`, with the tests in `tests/`.
- **TC-3** The build backend MUST be `uv_build`.
- **TC-4** `requires-python` MUST be `>=3.13`. It is one value for all tools,
  because a capability runs in the environment of its host. A higher value is
  a change of the standard, not of a project.
- **TC-5** Tools are written for Linux. Support for another operating system
  is not a requirement.
- **TC-6** A file `.python-version` SHOULD hold `3.13`. Without it `uv` takes the
  newest Python that it finds, and the tests then do not run on the lowest
  version that the tool supports.

```bash
uv sync                    # install, also after a change of pyproject.toml
uv add <pkg>               # runtime dependency
uv add --dev <pkg>         # development dependency
uv run <tool>              # run
uv run pytest -q           # test
uv run ruff check --fix    # lint
uv lock --upgrade          # move to current versions
```

## Libraries

- **TC-10** The library in this table MUST be used for its job. A project
  does not add a second library for the same job.

| Job                               | Library                     |
| --------------------------------- | --------------------------- |
| Command line                      | Typer                       |
| Terminal output                   | Rich                        |
| Terminal interface                | Textual                     |
| HTTP API                          | FastAPI, served by uvicorn  |
| Validation, settings, API schemas | pydantic v2                 |
| HTTP client                       | `httpx`                     |
| Reading TOML                      | `tomllib`                   |
| Writing TOML                      | `tomlkit`                   |
| Paths for config, state and cache | `platformdirs`              |
| Lint and format                   | `ruff`                      |
| Tests                             | `pytest`                    |
| Parts that all tools share        | `stdkit` (see `library.md`) |

- **TC-11** A new runtime dependency SHOULD have a reason that fits in one
  sentence. Check the standard library first (`sqlite3`, `dataclasses`,
  `enum.StrEnum`, `hashlib`, `logging`).
- **TC-12** A front end that not every user needs MUST be an optional extra:
  `tui` for Textual, `api` for FastAPI and uvicorn. When that front end is the
  purpose of the tool, its libraries are normal dependencies.

## Versions

- **TC-20** A dependency MUST be declared with a lower bound only
  (`typer>=0.27`). No upper bound and no exact pin, so that the tools move to
  new versions together.
- **TC-21** `uv.lock` MUST be committed. It is the record of what was tested.
- **TC-22** The locked versions SHOULD be raised regularly with
  `uv lock --upgrade`, followed by the tests.

## Lint

- **TC-30** `ruff` MUST run with this configuration:

```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "W", "SIM"]
```

## Skeleton

```toml
[project]
name = "inventory"
version = "0.1.0"
description = "One line that says what the tool does"
readme = "README.md"
requires-python = ">=3.13"
dependencies = ["stdkit>=0.3", "typer>=0.27", "rich>=15", "pydantic>=2"]

[project.optional-dependencies]
tui = ["stdkit[tui]>=0.3"]
api = ["stdkit[api]>=0.3"]

[project.scripts]
inventory = "inventory.cli:app"

[project.entry-points."stdkit.capabilities"]
inventory = "inventory.cli:app"

[project.entry-points."stdkit.settings"]
inventory = "inventory.config:Settings"

[dependency-groups]
dev = ["pytest>=9", "ruff>=0.6"]

[build-system]
requires = ["uv_build"]
build-backend = "uv_build"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

## Installation

- **TC-40** A user installs a tool with `uv tool install <source>`. Each tool
  gets its own environment.
- **TC-41** A user adds a capability to a tool by installing it into that
  environment: `uv tool install <tool> --with <capability>`. No code of the
  tool changes (see `capability.md`).
- **TC-42** `stdkit` is not on a package index. A project MUST name its source in
  `[tool.uv.sources]`: a git repository for a project with CI, a local path only
  for local work. `scripts/new_tool.py` writes this table.
