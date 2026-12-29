# Capabilities and hosts

## Terms

- A **capability** is one coherent piece of functionality with a pure core and
  one or more front ends. It is the unit of design.
- A **host** is the program that the user started. It has a console script and
  a root command.
- A **tool** is a distribution with a console script. It is a host, and it
  contains one or more capabilities.

Every tool is a host, and most tools also offer their capabilities to other
hosts. A capability that is installed in the environment of a host appears in
that host: as commands, as API routes and at the extension points the host
defines.

- **CAP-1** New functionality MUST be designed as a capability, also when
  only one tool needs it today.
- **CAP-2** A capability MUST work in the same way alone and mounted. It does
  not know which of the two it is.

## The contract

- **CAP-10** A capability MUST offer these names. They are all that a host
  relies on.

| Name                           | Meaning                                                                                 |
| ------------------------------ | --------------------------------------------------------------------------------------- |
| `<capability>.cli:app`         | A Typer app.                                                                            |
| `<capability>.config:Settings` | A pydantic model with a default for every field. Only when the capability has settings. |
| `<capability>.api:router`      | A FastAPI `APIRouter` with no prefix. Only when the capability has an API.              |
| `<capability>.__init__`        | The names that other code can import.                                                   |

- **CAP-11** One name MUST be used for the capability everywhere: the entry
  point, the command, the config table, the API prefix and the package. The
  name is lower case, one word or words joined with `_` in Python and `-` on
  the command line.

## Registration

- **CAP-20** A capability MUST be registered through entry points, in the
  `pyproject.toml` of its distribution. A host does not name a capability in
  its code.

```toml
[project.entry-points."stdkit.capabilities"]
inventory = "inventory.cli:app"

[project.entry-points."stdkit.settings"]
inventory = "inventory.config:Settings"

[project.entry-points."stdkit.routers"]
inventory = "inventory.api:router"
```

- **CAP-21** A tool that is one capability MUST use the app of that
  capability as its root command, and registers the same app as an entry
  point so that other hosts can mount it.
- **CAP-22** A tool that holds several capabilities MUST have a root app of
  its own, and registers each capability as an entry point. It mounts its own
  capabilities through the same mechanism as foreign ones.

## Mounting

- **CAP-30** A host MUST mount every capability of the group
  `stdkit.capabilities` that is installed in its environment, under the name
  of the entry point. It skips the entry point that is its own root app.
  (`stdkit.cli.mount_capabilities`)

```python
# <tool>/cli.py of a tool with several capabilities
from stdkit.cli import mount_capabilities, root_app

app = root_app("toolbox", help="All my tools in one command.")
mount_capabilities(app)
```

- **CAP-31** A capability that cannot be loaded MUST NOT stop the host. The
  host writes one warning to stderr that names the capability and the cause,
  and continues.
- **CAP-32** Two capabilities with the same name, or a capability with the
  name of a command of the host, MUST be an error at startup that names both
  sources.
- **CAP-33** A host with an API MUST mount every router of the group
  `stdkit.routers` at `/api/v1/<capability>` (see `api.md`).
- **CAP-34** A host that offers more than commands and routes to its
  capabilities (for example a panel, an exporter, a tool for an assistant)
  MUST define an entry point group of its own, named `<host>.<point>`, and
  document the type that an entry must have. A capability does not reach into
  the host to add itself.

- **CAP-35** Mounting MUST happen when the host starts, not when its module is
  imported. `mount_capabilities` only marks the app. Two tools that each mount
  the other would otherwise import each other without end (`ARC-21`).
- **CAP-36** A root app that is mounted into another host MUST lose what belongs
  to a root: its callback, `--version`, `--verbose` and its `config` group
  (`stdkit.cli.mount_capabilities` removes them). The commands stay.

## Host context

A capability needs three facts from its host: the name of the application, and
with it the place of the config file and of the state. They arrive through the
Typer context.

- **CAP-40** The root callback of the host MUST put a `Host` object into the
  Typer context (`stdkit.cli.root_app` does this). A callback of a mounted
  capability does not replace it.
- **CAP-41** A capability MUST take the application name and all paths from
  that object (`stdkit.host.current(ctx)`). It does not build a path from its
  own name.

```python
@app.command()
def scan(ctx: typer.Context, target: str) -> None:
    host = current(ctx)
    settings = load_settings(Settings, "inventory", host)
    ...
```

## Independence

- **CAP-50** A capability MUST NOT import its host. What it needs arrives as
  an argument or through the host context.
- **CAP-51** A capability MUST import another capability only through its
  `__init__.py`, and declares it as a dependency.
- **CAP-52** A capability MUST own its config table, its errors and its tests.
- **CAP-53** Code that several capabilities need and that is not in `stdkit`
  SHOULD move into a package of its own that holds no logic of one
  capability. It moves there when the second capability needs it, not before.
- **CAP-54** Where a capability uses another one only when it is installed,
  it MUST find it through an entry point and work without it. A feature that
  is absent for that reason is shown as not available, with the reason (see
  `interface.md`).
