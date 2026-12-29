# Architecture

Every tool has the same three layers and the same file names. The aim is that
logic can be tested without a terminal, shown by more than one front end, and
moved to another tool without a rewrite.

## Layers

```
front ends      cli.py   tui/   api/   web/     know Typer, Rich, Textual, FastAPI
                   |       |      |      |
session         session.py                      shared live state, when needed
                   |
core            models.py  errors.py  config.py  <domain modules>
```

- **ARC-1** Imports MUST go downward only. The core imports no session and no
  front end. The session imports no front end. A front end does not import
  another front end. The one exception is the command that starts a front end:
  `cli.py` imports `tui/` or `api/` inside that function (`TUI-1`).
- **ARC-2** The core MUST be pure logic. It imports no Typer, Rich, Textual,
  FastAPI or uvicorn. It takes its input as arguments and returns result
  objects. It does not print, does not read the command line or the config
  file, and does not end the process.
- **ARC-3** A session MUST exist when more than one front end shows the same
  live state. It holds the model, the running jobs and the selection. Front
  ends read the session; they do not load the data a second time.
- **ARC-4** A front end MUST only translate: input of its medium into calls of
  the core or the session, and result objects into output of its medium.
- **ARC-5** A test MUST prove ARC-1 and ARC-2 for each package
  (`stdkit.testing.assert_layers`).

## Data

- **ARC-10** A result MUST be data: a frozen dataclass, with `StrEnum` for a
  fixed vocabulary. Rendering reads result objects and nothing else.
- **ARC-11** pydantic models SHOULD be used where data crosses a boundary and
  is validated: settings, API bodies, files that are read. Results inside the
  tool are dataclasses. A record that a file stores can stay one frozen pydantic
  model, next to the owner of the file; it does not need a second type.
- **ARC-12** A list, a filter, a sort order or an export MUST be computed in
  one function, in the core or the session. Every front end calls that
  function. The same list is not derived in a second place.
- **ARC-13** One function MUST decide what a record contains. Each front end
  that shows the record calls it.

## Side effects

- **ARC-20** Each kind of access to the system (a set of files, an external
  program, a network service) MUST have one owner module. Other modules call
  the owner. This is what makes the rest testable without a host.
- **ARC-21** An import MUST have no side effect. At import time no file is
  created, no logging is configured, no network is used and no external
  program is started.
- **ARC-22** A heavy import, or one that few commands need, MUST be lazy:
  inside the function that needs it. `import <package>.cli` stays cheap,
  because a host imports the CLI module of every capability at startup.
  An owner module is part of the core layer. It is the one place where the core
  touches the system; the other core modules stay pure (`ARC-2`) and take what it
  read as arguments.
- **ARC-23** An external program MUST be found through a setting that holds
  its path or name. A test can then put a stub in its place.

- **ARC-24** A call to a network service SHOULD have a time limit, and SHOULD NOT
  follow a redirect while it carries a key. The key then stays with the address
  that the user set (`CFG-21`).

## Package layout

- **ARC-30** A capability MUST use these names for these jobs. A file that a
  capability does not need is not created.

```
src/<capability>/
  __init__.py     the public names, re-exported
  models.py       result and domain types
  errors.py       <Capability>Error and its subclasses
  texts.py        the texts for the user (UI-36)
  config.py       Settings: one pydantic model
  <domain>.py     pure logic
  <owner>.py      one kind of system access (ARC-20): store.py, git.py
  session.py      shared live state
  cli.py          app = typer.Typer(...)
  render.py       Rich rendering of result objects
  tui/            terminal interface
  api/            router = APIRouter(...), schemas.py
  web/            browser front end: templates, static files
tests/
  test_<module>.py
```

- **ARC-31** `__init__.py` MUST be the only import surface for code outside
  the package. Other code does not import a submodule.
- **ARC-32** A module that grows too large SHOULD become a package of the same
  name whose `__init__.py` re-exports the old public names. Import paths that
  exist keep working.
- **ARC-33** A distribution that holds more than one capability MUST give each
  its own subpackage with this layout (`src/<package>/<capability>/`) and its
  own tests (`tests/<capability>/`).
