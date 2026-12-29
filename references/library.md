# The shared library

`stdkit` is one distribution that holds the parts every tool
needs. It is the implementation of the rules in this folder that would
otherwise be written again in each project. This file specifies its content.
It lives in the same repository as the standard, in `stdkit/`. It has version
0.4.0: the step to `1.0.0` is a decision of the user (`REL-4`).

## Rules for the library

- **LIB-1** A tool MUST use `stdkit` for a job that `stdkit` does. It does
  not have its own console module, config loader, command boundary or model
  client.
- **LIB-2** `stdkit` MUST NOT hold logic of a capability, and imports no
  tool.
- **LIB-3** Code SHOULD move into `stdkit` when a second tool needs it, not
  before.
- **LIB-4** `stdkit` MUST follow this standard itself: the layers, the lazy
  imports, the tests.
- **LIB-5** Textual, FastAPI and uvicorn MUST be extras of `stdkit` (`tui`,
  `api`). `stdkit.tui` and `stdkit.api` are imported only by code that needs
  them.
- **LIB-6** A change that breaks a tool MUST raise the first number of the
  version of `stdkit`, or its second number while the first is `0` (`REL-4`).
  Tools declare `stdkit>=<N>`.
- **LIB-7** `httpx` MUST be an extra of `stdkit` (`models`). A tool that uses a
  model server declares `stdkit[models]`. A tool that calls another service
  declares `httpx` itself (`TC-10`).

## Modules

| Module           | Owns                                                             | Rules it implements                                                                |
| ---------------- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `stdkit.console` | The two consoles and the questions                               | `CLI-30` to `CLI-33`, `CLI-36`, `CLI-50`, `CLI-51`, `UI-4`                         |
| `stdkit.errors`  | The base error                                                   | `CLI-40`                                                                           |
| `stdkit.files`   | Atomic writes                                                    | `CFG-32`                                                                           |
| `stdkit.host`    | The host context and its paths                                   | `CAP-40`, `CAP-41`, `CFG-2`                                                        |
| `stdkit.cli`     | The root app, the command boundary, mounting, the `config` group | `CAP-30` to `CAP-32`, `CLI-10`, `CLI-11`, `CLI-41` to `CLI-43`, `CLI-60`, `COD-22` |
| `stdkit.config`  | Loading, layers, writing, the example file                       | `CFG-11` to `CFG-13`, `CFG-20` to `CFG-34`, `CFG-41`                               |
| `stdkit.secrets` | Password hashes                                                  | `CFG-43`                                                                           |
| `stdkit.models`  | The model server protocol and its implementations                | `LLM-1`, `LLM-2`, `LLM-10`, `LLM-21` to `LLM-23`                                   |
| `stdkit.api`     | The application factory, the origin check, the server            | `API-3`, `API-8`, `API-9`, `API-30`, `API-32`, `API-33`, `CAP-33`                  |
| `stdkit.tui`     | The base app, key table, hint bar, help overlay, row list        | `TUI-2`, `TUI-10` to `TUI-14`, `TUI-41`, `TUI-45`, `UI-21`, `UI-23`, `UI-24`       |
| `stdkit.testing` | Fixtures and checks for tests                                    | `ARC-5`, `TST-11`, `TST-22`, `LLM-4`                                               |

## Interfaces

### `stdkit.console`

```python
out: Console                      # stdout: results
err: Console                      # stderr: everything else
def escape(text: object) -> str   # make data safe for Rich markup
def error(message: str) -> None   # "error: ..." on err
def warning(message: str) -> None
def hint(message: str) -> None
def info(message: str) -> None    # one plain line on err
def line(text: object) -> None    # one line of result on out: no markup, no wrap
def table(rows: Table) -> None    # a table on out; on a pipe it cuts no cell
def confirm(question: str, *, yes: bool = False, option: str = "--yes") -> bool
    # asks on err, the default is no; `yes` skips it; no terminal: a ToolError, exit 2
def ask_hidden(question: str, *, source: str) -> str
    # a value the screen must not show; read from the terminal with echo off;
    # no terminal: a ToolError, exit 2, whose hint names `source` ("as an argument")
def choose(question: str, options: Sequence[str], *, option: str) -> int | None
    # a numbered list on err; the index, or None for no answer (the safe one);
    # an answer outside the list: exit 2; no terminal: exit 2, the hint names `option`
def stdin_is_terminal() -> bool   # whether a question can be asked; invoke(terminal=True) sets it
def status(text: str) -> ContextManager[None]  # a spinner on a terminal, nothing on a pipe
```

Both consoles write plain text when their stream is not a terminal. A message
is never wrapped.

### `stdkit.errors`

```python
class ToolError(Exception):
    exit_code: int = 1
    hint: str | None = None       # printed as "hint: ..." after the message
    def __init__(self, message: str, *, hint: str | None = None) -> None
```

A subclass can set `exit_code`. For the API it can set `status_code`; the default
is 400.

### `stdkit.files`

```python
def write_atomic(path: Path, text: str, *, mode: int = 0o644) -> None
```

It writes beside the target and renames (`CFG-32`). The module that owns a file calls it.

### `stdkit.host`

```python
@dataclass(frozen=True)
class Host:
    name: str
    version: str
    config_file: Path             # user_config_path(name) / "config.toml"
    state_dir: Path
    cache_dir: Path
    project_file: Path | None     # nearest <name>.toml, or None
    verbose: bool

def make_host(name: str, *, project_config: bool = False, verbose: bool = False) -> Host
def current(ctx: typer.Context) -> Host
```

`current` reads the object that the root callback stored. The paths are
computed, not created; a directory is made by the code that writes into it.

### `stdkit.cli`

```python
def root_app(name: str, *, help: str, project_config: bool = False) -> typer.Typer
def mount_capabilities(app: typer.Typer) -> None
```

`root_app` returns a Typer app that follows `cli.md`: `-h` and `--help`, help
for a call with no command, `--version`, `--verbose`, the `config` group, the
`Host` object in the context, the logging setup and the command boundary for
`ToolError`, `KeyboardInterrupt` and `typer.Exit`. A tool that is one
capability calls it once to build its `app`.

`mount_capabilities` marks the app. When the host starts, the app loads the
group `stdkit.capabilities` and adds each entry. It skips the entry that is
the given app, removes what belongs to a root (`CAP-36`), warns about an entry
that cannot be loaded and fails on a name that is used twice.

### `stdkit.config`

```python
UserOnly: object                  # marker: Annotated[str, UserOnly]

def load_settings[S: BaseModel](model: type[S], table: str, host: Host) -> S
def sources(model: type[BaseModel], table: str, host: Host) -> dict[str, str]
def write_settings(table: str, values: dict[str, object | None], host: Host,
                   *, models: dict[str, type[BaseModel]] | None = None) -> Path
def parse_value(model: type[BaseModel], table: str, key: str, text: str) -> object
def example_toml(models: dict[str, type[BaseModel]]) -> str
def write_example(host: Host) -> Path
def installed_settings() -> dict[str, type[BaseModel]]
def user_only_keys(model: type[BaseModel]) -> list[str]
```

`load_settings` merges default, user config and project config, refuses a
user-only key in a project config, and raises a `ToolError` that names the key
and the file. `sources` gives, per key, where its value came from.
`write_settings` checks, edits with `tomlkit`, writes beside the file and
renames; `None` removes a key. `installed_settings` loads the group
`stdkit.settings`. A key of a nested table is dotted (`keys.open`). A `SecretStr`
field is user-only without a marker (`CFG-40`).

### `stdkit.secrets`

```python
def hash_password(password: str) -> str      # "scrypt$<salt>$<hash>"
def verify_password(password: str, stored: str) -> bool
```

### `stdkit.models`

```python
class ModelServerSettings(BaseModel):         # table [model_server]
    provider: Provider = Provider.OLLAMA      # StrEnum: ollama, openai
    base_url: Annotated[str, UserOnly] = ""   # empty: no server configured
    api_key: SecretStr | None = None
    model: str = ""
    timeout_s: float = 60

class ModelServer(Protocol):
    def models(self) -> list[str]: ...
    def chat(self, messages: list[Message], *, model: str | None = None,
             tools: list[Tool] | None = None, max_tokens: int | None = None,
             ) -> Iterator[Event]: ...
    def complete(self, prefix: str, suffix: str = "", *, model: str | None = None,
                 max_tokens: int | None = None) -> Iterator[str]: ...
    def cancel(self) -> None: ...             # close the live connection

def connect(settings: ModelServerSettings, *, transport=None) -> ModelServer | None
```

`Message`, `Tool` and `Event` are frozen dataclasses in one shape for all
providers; each implementation translates to the format of its server. `Event`
has a `type` (`text`, `tool_call`, `done`, `error`). `connect` returns `None`
when no server is configured; `transport` takes an `httpx.MockTransport` in a
test of the client itself. A failure of a call is a `ModelServerError`
(a `ToolError`); the capability applies its failure policy (`LLM-20`).

### `stdkit.api`

```python
def create_app(host: Host, *, routers: dict[str, APIRouter] | None = None) -> FastAPI
def serve(app: FastAPI, *, address: str = "127.0.0.1", port: int,
          beside_tui: bool = False, access_log: bool = True) -> None
```

`create_app` mounts the given routers, or those of the group
`stdkit.routers`, at `/api/v1/<name>`, turns the interactive documentation
off, serves `/api/openapi.json`, refuses a request that changes state and
comes from another origin, and turns a `ToolError` into a 4xx response.
`serve` writes the address to stderr, with a warning when it is not loopback,
and with `beside_tui` turns off the loggers and the signal handling of
uvicorn. `access_log=False` turns off uvicorn's line per request, which holds
the address of the client.

### `stdkit.tui`

```python
class BaseApp(App): ...           # ansi-dark, transparent base styles, hint bar, "?" help
    KEYS: Sequence[KeyAction]     # the default keys of the subclass
    def __init__(self, keys: Mapping[str, str] | None = None) -> None  # from Settings
    def compose_content(self) -> ComposeResult   # the subclass overrides this
class KeyAction: ...              # frozen: action, label, key
class KeyTable: ...               # action -> key, read from [<capability>.keys]
def format_key(key: str) -> str   # one spelling of a key for hints and help
class HintBar(Static): ...        # shows the keys that work now; drops in a fixed order
class HelpScreen(ModalScreen): ...
class RowList[T](OptionList):     # cursor and marks by identity of the record
    def __init__(self, *, identity: Callable[[T], str], render_row: Callable[[T], str],
                 id: str | None = None) -> None
    def show(self, records: Sequence[T]) -> None   # build again; the cursor stays
    current: T | None
    marked: set[str]
    def selection(self) -> list[T]
    def toggle_mark(self) -> None
class ChoiceScreen(ModalScreen): ...   # a choice as an OptionList; the safe answer first
```

### `stdkit.testing`

A pytest plugin, registered through the entry point group `pytest11`. It is
active in every project that has `stdkit` installed.

```python
# fixtures
isolated_home    # autouse: private XDG_* folders, beside tmp_path and not in it
plain_consoles   # autouse: console.out and console.err without colour or style
host             # a Host named "testtool", for a test of a library function. A test
                 # of a command uses make_host("<tool>"): `host` has other paths

# helpers
def invoke(app: typer.Typer, *args: str, input: str | None = None,
           terminal: bool = False) -> Result
    # Result: exit_code, stdout, stderr; terminal=True lets console.confirm read input
def assert_layers(package: str) -> None
    # fails when a core or session module imports a front end library,
    # or a front end imports another front end
def assert_settings(model: type[BaseModel], *, user_only: set[str] = frozenset()) -> None
    # proves CFG-10 for a model and pins the list of user-only keys
class FakeModelServer: ...        # a ModelServer with scripted replies; records its calls
```

`assert_layers` reads the source, so it also finds an import inside a function.
`cli.py` can import another front end inside a function (`ARC-1`).
