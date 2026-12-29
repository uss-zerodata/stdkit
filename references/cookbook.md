# Cookbook

Code for what the template does not show. It extends the tool that
`scripts/new_tool.py` creates, here named `inventory`. This guide holds no rules. Each
block starts with `# file:` or `# append:` and names its place. `scripts/verify_skill.py`
applies them all to a new tool and runs its tests. The messages are inline here to keep
the blocks short; a tool keeps them in `texts.py` (`UI-36`).

## Contents

- [An option that several commands share](#an-option-that-several-commands-share)
- [An owner module for an external program](#an-owner-module-for-an-external-program)
- [A stub for an external program](#a-stub-for-an-external-program)
- [State in a file](#state-in-a-file)
- [An HTTP client](#an-http-client)
- [Settings with a target, a secret and keys](#settings-with-a-target-a-secret-and-keys)
- [A terminal interface](#a-terminal-interface)
- [An API with a stream](#an-api-with-a-stream)
- [A language model feature](#a-language-model-feature)

## An option that several commands share

One `Annotated` alias, with the default from the core (`CLI-22`).

```python
# append: src/inventory/cli.py
Limit = Annotated[int, typer.Option("--limit", help="Show at most this many items.")]


@app.command(no_args_is_help=True)
def tags(
    repository: Annotated[Path, typer.Argument(help="The repository to read.")],
    limit: Limit = DEFAULT_LIMIT,
) -> None:
    """List the tags of a repository."""
    for tag in read_tags(repository, limit=limit):
        console.line(tag)
```

The alias imports Typer, so it stays in `cli.py`: a module beside the core that imports
Typer is a fault that `assert_layers` finds. The command needs one import more:

```python
# prepend: src/inventory/cli.py
from .tags import DEFAULT_LIMIT, read_tags
```

## An owner module for an external program

The one module that runs the program (`ARC-20`). Its path is an argument, and a front
end takes it from a setting (`ARC-23`). The core receives text or result objects.

```python
# file: src/inventory/tags.py
"""Owner of the git program: reads the tags of a repository. Holds no rendering."""

from __future__ import annotations

import subprocess
from pathlib import Path

from .errors import InventoryError

DEFAULT_LIMIT = 20


def read_tags(repository: Path, *, git: str = "git", limit: int = DEFAULT_LIMIT) -> list[str]:
    try:
        done = subprocess.run(
            [git, "-C", str(repository), "tag", "--list"],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        raise InventoryError(
            f"Reading tags failed: {git} is not installed.",
            hint="Set inventory.git to its path.",
        ) from None
    if done.returncode != 0:
        raise InventoryError(f"Reading tags failed: {done.stderr.strip()}.")
    return done.stdout.splitlines()[:limit]
```

## A stub for an external program

A small script in the place of the program (`TST-12`). The test needs no real git.

```python
# file: tests/test_tags.py
from __future__ import annotations

import stat
import sys
from pathlib import Path

import pytest

from inventory import InventoryError
from inventory.tags import read_tags


def stub(folder: Path, body: str) -> str:
    path = folder / "git-stub"
    path.write_text(f"#!{sys.executable}\nimport sys\n{body}\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


def test_tags_are_read_and_limited(tmp_path: Path):
    git = stub(tmp_path, 'print("v1\\nv2\\nv3")')
    assert read_tags(tmp_path, git=git, limit=2) == ["v1", "v2"]


def test_failure_names_the_cause(tmp_path: Path):
    git = stub(tmp_path, 'print("not a repository", file=sys.stderr); sys.exit(128)')
    with pytest.raises(InventoryError, match="not a repository"):
        read_tags(tmp_path, git=git)


def test_missing_program_gives_a_hint(tmp_path: Path):
    with pytest.raises(InventoryError) as error:
        read_tags(tmp_path, git=str(tmp_path / "nothing"))
    assert error.value.hint
```

## State in a file

A capability that keeps data. `store.py` owns the file (`ARC-20`). The other modules
work on the loaded value, so they stay pure. The file is validated when it is read
(`ARC-11`), and written atomically. A record that the core also returns stays this frozen
model (`ARC-11`). Give each record an identity that is not its place
in the list, so that a later change of the order breaks nothing (`TUI-42`).

```python
# file: src/inventory/store.py
"""Owner of items.json: load and save. Holds no logic about what an item means."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError
from stdkit.files import write_atomic

from .errors import InventoryError

FILE_NAME = "items.json"


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: int
    name: str


class Items(BaseModel):
    model_config = ConfigDict(extra="forbid")

    next_id: int = 1  # never used twice: an id in a script stays valid
    items: list[Item] = []


def load(state_dir: Path) -> Items:
    path = state_dir / FILE_NAME
    try:
        return Items.model_validate_json(path.read_text())
    except FileNotFoundError:
        return Items()
    except OSError as e:
        raise InventoryError(f"Reading {path} failed: {e.strerror}.") from None
    except ValidationError as e:  # one line: the text of pydantic has several (UI-32)
        raise InventoryError(f"Reading {path} failed: {e.errors()[0]['msg']}.") from None


def save(state_dir: Path, items: Items) -> None:
    path = state_dir / FILE_NAME
    try:
        write_atomic(path, items.model_dump_json(indent=2))
    except OSError as e:
        raise InventoryError(f"Writing {path} failed: {e.strerror}.") from None
```

`cli.py` loads, calls the core, saves: this is translation (`ARC-4`). A destroying
command asks through `stdkit.console.confirm` (`CLI-50`, `CLI-51`, `CLI-52`). The name
of a command in a hint breaks when the tool is mounted, so write "the add command", not
`inventory add` (`CAP-2`).

```python
# append: src/inventory/cli.py
@app.command(no_args_is_help=True)
def remove(
    ctx: typer.Context,
    item: Annotated[int, typer.Argument(help="The id of the item.")],
    yes: Annotated[bool, typer.Option("--yes", "-y", help="Do not ask.")] = False,
) -> None:
    """Take an item out of the list."""
    state_dir = current(ctx).state_dir
    items = store.load(state_dir)
    match = next((entry for entry in items.items if entry.id == item), None)
    if match is None:
        raise InventoryError(f"Removing {item} failed: no such item.")
    if not console.confirm(f"Remove {match.name}? This cannot be undone.", yes=yes):
        console.info("Nothing changed.")
        return
    items.items.remove(match)
    store.save(state_dir, items)
    console.info(f"{match.name} removed.")
```

```python
# prepend: src/inventory/cli.py
from . import store
from .errors import InventoryError
```

```python
# file: tests/test_store.py
from __future__ import annotations

from pathlib import Path

import pytest
from stdkit.host import make_host
from stdkit.testing import invoke

from inventory import InventoryError, store
from inventory.cli import app


def state() -> Path:
    # The `host` fixture has the name "testtool": its paths are not those of this tool.
    return make_host("inventory").state_dir


def seed() -> None:
    store.save(state(), store.Items(next_id=2, items=[store.Item(id=1, name="a")]))


def test_missing_file_is_an_empty_list(tmp_path: Path):
    assert store.load(tmp_path).items == []


def test_damaged_file_names_the_file(tmp_path: Path):
    (tmp_path / store.FILE_NAME).write_text("{")
    with pytest.raises(InventoryError, match="items.json"):
        store.load(tmp_path)


def test_write_failure_names_the_file(tmp_path: Path):
    (tmp_path / "state").write_text("a file, not a folder")
    with pytest.raises(InventoryError, match="Writing"):
        store.save(tmp_path / "state", store.Items())


def test_remove_asks_and_yes_removes():
    seed()
    result = invoke(app, "remove", "1", input="y\n", terminal=True)
    assert result.exit_code == 0
    assert store.load(state()).items == []


def test_answer_no_changes_nothing():
    seed()
    result = invoke(app, "remove", "1", input="n\n", terminal=True)
    assert result.exit_code == 0
    assert len(store.load(state()).items) == 1


def test_no_terminal_fails_and_names_the_option():
    seed()
    result = invoke(app, "remove", "1")
    assert result.exit_code == 2
    assert "--yes" in result.stderr
    assert len(store.load(state()).items) == 1
```

## An HTTP client

The owner of a network service (`ARC-20`). `httpx` is imported inside the function
(`ARC-22`), and the `transport` argument is the seam (`TST-12`). A tool without a model
server declares `httpx` itself (`LIB-7`). Each failure that a user can meet becomes an
error with a cause, and a message never holds the token (`CFG-42`).

```python
# file: src/inventory/report.py
"""Owner of the report server: sends one document. Holds no knowledge of its content."""

from __future__ import annotations

from typing import Any

from pydantic import SecretStr

from .errors import InventoryError

TIMEOUT_S = 10


def send_report(
    url: str, token: SecretStr | None, body: str, *, transport: Any = None
) -> None:
    import httpx

    if not url:
        raise InventoryError(
            "Push is not available: no server is set.", hint="Set inventory.server_url."
        )
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token.get_secret_value()}"
    try:
        # follow_redirects stays off, so the token goes only to this address (ARC-24).
        with httpx.Client(timeout=TIMEOUT_S, transport=transport) as client:
            response = client.post(url, content=body, headers=headers)
    except httpx.TimeoutException:
        raise InventoryError(f"Push failed: {url} did not answer in {TIMEOUT_S} s.") from None
    except httpx.InvalidURL:  # it is no HTTPError (httpx 0.28)
        raise InventoryError(f"Push failed: {url} is no valid address.") from None
    except httpx.HTTPError as e:
        cause = str(e) or type(e).__name__  # some errors of httpx have no text
        raise InventoryError(
            f"Push failed: {url} cannot be reached: {cause}.", hint="Check that the server runs."
        ) from None
    if response.status_code in (401, 403):
        raise InventoryError(f"Push failed: {url} refused the token.")
    if not response.is_success:
        raise InventoryError(f"Push failed: {url} answered {response.status_code}.")
```

```python
# append: src/inventory/cli.py
@app.command(no_args_is_help=True)
def push(
    ctx: typer.Context,
    folder: Annotated[Path, typer.Argument(help="The folder to report.")],
) -> None:
    """Send the scan of a folder to the report server."""
    settings = load_settings(Settings, "inventory", current(ctx))
    body = render.as_json(scan_folder(folder))
    with console.status("Pushing the report."):
        send_report(settings.server_url, settings.token, body)
    console.info(f"Report sent to {settings.server_url}.")
```

```python
# prepend: src/inventory/cli.py
from .report import send_report
```

The test of a command reaches the seam by binding a fake transport to the function that
`cli.py` imported (`TST-12`).

```python
# file: tests/test_report.py
from __future__ import annotations

from functools import partial
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr
from stdkit.testing import invoke

from inventory import InventoryError
from inventory.cli import app
from inventory.report import send_report

URL = "http://report.example"


def fake(status: int = 200, failure: Exception | None = None) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        if failure:
            raise failure
        return httpx.Response(status)

    return httpx.MockTransport(handle)


def test_token_is_sent():
    seen = {}

    def handle(request: httpx.Request) -> httpx.Response:
        seen.update(request.headers)
        return httpx.Response(200)

    send_report(URL, SecretStr("t"), "{}", transport=httpx.MockTransport(handle))
    assert seen["authorization"] == "Bearer t"


def test_server_down_names_the_address():
    with pytest.raises(InventoryError, match="cannot be reached") as error:
        send_report(URL, None, "{}", transport=fake(failure=httpx.ConnectError("refused")))
    assert error.value.hint


def test_refused_token_is_not_in_the_message():
    with pytest.raises(InventoryError) as error:
        send_report(URL, SecretStr("s3cret"), "{}", transport=fake(401))
    assert "s3cret" not in str(error.value)


def test_bad_address_is_a_message():
    with pytest.raises(InventoryError, match="no valid address"):
        send_report("http://x:notaport", None, "{}", transport=fake())


def test_error_without_text_still_has_a_cause():
    with pytest.raises(InventoryError, match="ReadError"):
        send_report(URL, None, "{}", transport=fake(failure=httpx.ReadError("")))


def test_no_address_is_not_available():
    with pytest.raises(InventoryError, match="not available"):
        send_report("", None, "{}")


def test_command_through_the_seam(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("inventory.cli.send_report", partial(send_report, transport=fake()))
    invoke(app, "config", "set", "inventory.server_url", URL)
    result = invoke(app, "push", str(tmp_path))
    assert result.exit_code == 0
    assert result.stdout == ""
```

## Settings with a target, a secret and keys

A nested model becomes the table `[inventory.keys]` (`CFG-50`).

```python
# file: src/inventory/config.py
"""The settings of inventory: the table [inventory]. It holds no logic and reads no file."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr
from stdkit.config import UserOnly


class Keys(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mark: str = Field("space", description="Mark the item under the cursor.")
    quit: str = Field("q", description="End the program.")


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    include_hidden: bool = Field(False, description="Count files whose name starts with a dot.")
    server_url: Annotated[str, UserOnly] = Field(
        "", description="The report server. The scan of a folder is sent there."
    )
    token: SecretStr | None = Field(None, description="The token for the report server.")
    keys: Keys = Field(default_factory=Keys, description="The keys of the terminal interface.")
```

The test pins the list of user-only keys, so that a change of it cannot go unseen
(`TST-21`):

```python
# file: tests/test_config.py
from __future__ import annotations

from stdkit.testing import assert_settings

from inventory.config import Settings


def test_settings():
    assert_settings(Settings, user_only={"server_url", "token"})
```

## A terminal interface

The action pattern, with work in a thread (`TUI-50`) and the states of `UI-10` to `UI-13`.

```python
# file: src/inventory/tui/__init__.py
"""The terminal interface of inventory. It reads the core and holds no logic of its own."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar

from stdkit.errors import ToolError
from stdkit.tui import BaseApp, KeyAction, RowList
from textual import work
from textual.app import ComposeResult
from textual.css.query import NoMatches
from textual.widgets import Static

from ..models import ScanResult, SuffixCount
from ..scan import scan_folder


def _row(count: SuffixCount) -> str:
    return f"{count.suffix:<12} {count.files}"


class InventoryApp(BaseApp):
    KEYS: ClassVar = [
        KeyAction("mark", "Mark", "space"),
        KeyAction("reload", "Reload", "r"),
        KeyAction("quit", "Quit", "q"),
    ]

    def __init__(self, folder: Path, keys: Mapping[str, str] | None = None) -> None:
        super().__init__(keys)
        self.folder = folder

    def compose_content(self) -> ComposeResult:
        yield Static(str(self.folder), id="title", markup=False)
        yield RowList(identity=lambda c: c.suffix, render_row=_row, id="rows")
        yield Static("", id="status", markup=False)

    def on_ready(self) -> None:
        self.query_one(RowList).focus()
        self.action_reload()

    def action_mark(self) -> None:
        self.query_one(RowList).toggle_mark()

    def action_reload(self) -> None:
        self.query_one("#status", Static).update(f"Loading {self.folder}.")
        self.load()

    @work(thread=True, exclusive=True, group="load")
    def load(self) -> None:
        try:
            result = scan_folder(self.folder)
        except ToolError as error:
            self.call_from_thread(self.show_failure, str(error))
            return
        self.call_from_thread(self.show_result, result)

    def show_result(self, result: ScanResult) -> None:
        try:
            self.query_one(RowList).show(result.counts)
            text = f"{result.total} files." if result.counts else "No files yet. Add files."
            self.query_one("#status", Static).update(text)
        except NoMatches:  # the screen is gone (TUI-52)
            return

    def show_failure(self, message: str) -> None:
        try:
            self.query_one("#status", Static).update(message)
        except NoMatches:
            return
```

The command imports the interface inside the function (`TUI-1`):

```python
# append: src/inventory/cli.py
@app.command(no_args_is_help=True)
def browse(
    ctx: typer.Context,
    folder: Annotated[Path, typer.Argument(help="The folder to browse.")],
) -> None:
    """Explore a folder in the terminal interface."""
    from .tui import InventoryApp

    settings = load_settings(Settings, "inventory", current(ctx))
    InventoryApp(folder, keys=settings.keys.model_dump()).run()
```

The test needs `pytest-asyncio` in the dev group and `asyncio_mode = "auto"`.

```python
# file: tests/test_tui.py
from __future__ import annotations

from pathlib import Path

from stdkit.tui import RowList
from textual.widgets import Static

from inventory.tui import InventoryApp


async def test_rows_appear_and_a_mark_sticks(tmp_path: Path):
    (tmp_path / "a.py").touch()
    (tmp_path / "b.txt").touch()
    app = InventoryApp(tmp_path)
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        await pilot.pause()
        rows = app.query_one(RowList)
        assert rows.option_count == 2
        await pilot.press("space")
        assert len(rows.marked) == 1


async def test_empty_and_failed_read_differently(tmp_path: Path):
    app = InventoryApp(tmp_path)
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert "No files yet" in str(app.query_one("#status", Static).render())
    app = InventoryApp(tmp_path / "nope")
    async with app.run_test() as pilot:
        await app.workers.wait_for_complete()
        await pilot.pause()
        assert "Scan failed" in str(app.query_one("#status", Static).render())
```

## An API with a stream

A route calls the core (`API-5`). The router has no prefix (`API-2`). Register it:
`[project.entry-points."stdkit.routers"]` with `inventory = "inventory.api:router"`.

```python
# file: src/inventory/api/schemas.py
"""The bodies of the API."""

from __future__ import annotations

from pydantic import BaseModel


class ScanRequest(BaseModel):
    folder: str


class SuffixBody(BaseModel):
    suffix: str
    files: int
```

```python
# file: src/inventory/api/__init__.py
"""The API of inventory. A route calls the core and holds no logic."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from ..scan import scan_folder
from .schemas import ScanRequest, SuffixBody

router = APIRouter()


@router.post("/scan")
def scan(body: ScanRequest) -> list[SuffixBody]:
    result = scan_folder(Path(body.folder))
    return [SuffixBody(suffix=c.suffix, files=c.files) for c in result.counts]


@router.post("/scan/stream")
async def scan_stream(body: ScanRequest, request: Request) -> StreamingResponse:
    async def lines() -> AsyncIterator[str]:
        for count in scan_folder(Path(body.folder)).counts:
            if await request.is_disconnected():  # API-24
                return
            yield json.dumps({"type": "count", "suffix": count.suffix, "files": count.files})
            yield "\n"
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson")
```

`API-34` allows no path from a client. These routes show the shape: in a real tool, the
body names an identifier, or a path that is resolved inside one root.

The command imports the API inside the function (`API-1`):

```python
# append: src/inventory/cli.py
DEFAULT_PORT = 8470


@app.command("serve")
def serve_command(
    ctx: typer.Context,
    host: Annotated[str, typer.Option("--host", help="Where the server listens.")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", help="The port.")] = DEFAULT_PORT,
) -> None:
    """Start the server and stay in the foreground."""
    from stdkit.api import create_app, serve

    serve(create_app(current(ctx)), address=host, port=port)
```

```python
# file: tests/test_api.py
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from stdkit.api import create_app

from inventory.api import router


def client(host) -> TestClient:
    return TestClient(create_app(host, routers={"inventory": router}))


def test_scan(host, tmp_path: Path):
    (tmp_path / "a.py").touch()
    response = client(host).post("/api/v1/inventory/scan", json={"folder": str(tmp_path)})
    assert response.json() == [{"suffix": ".py", "files": 1}]


def test_failure_is_a_4xx_with_detail(host, tmp_path: Path):
    body = {"folder": str(tmp_path / "nope")}
    response = client(host).post("/api/v1/inventory/scan", json=body)
    assert response.status_code == 400
    assert "Scan failed" in response.json()["detail"]


def test_stream_ends_with_done(host, tmp_path: Path):
    (tmp_path / "a.py").touch()
    response = client(host).post(
        "/api/v1/inventory/scan/stream", json={"folder": str(tmp_path)}
    )
    events = [json.loads(line) for line in response.text.splitlines()]
    assert [event["type"] for event in events] == ["count", "done"]
```

## A language model feature

The failure policy is in the docstring (`LLM-20`), the prompt is one constant
(`LLM-30`), the server is an argument (`LLM-3`), and the reply is validated (`LLM-24`).

```python
# file: src/inventory/describe.py
"""Suggests a one-line description of a folder.

Failure policy: background aid. Every failure gives no result, and the user is not
interrupted.
"""

from __future__ import annotations

from stdkit.models import Message, ModelServer, ModelServerError

from .models import ScanResult

MAX_REPLY_TOKENS = 60
MAX_LENGTH = 120
PROMPT = "Describe in one line a folder with these file suffixes: {suffixes}"


def suggest_description(result: ScanResult, server: ModelServer | None) -> str | None:
    if server is None:
        return None
    suffixes = ", ".join(count.suffix for count in result.counts)
    messages = [Message("user", PROMPT.format(suffixes=suffixes))]
    try:
        events = server.chat(messages, max_tokens=MAX_REPLY_TOKENS)
        text = "".join(event.text for event in events if event.type == "text")
    except ModelServerError:
        return None
    line = text.strip().splitlines()[0] if text.strip() else ""
    return line if line and len(line) <= MAX_LENGTH else None
```

```python
# file: tests/test_describe.py
from __future__ import annotations

from stdkit.models import ModelServerError
from stdkit.testing import FakeModelServer

from inventory.describe import suggest_description
from inventory.models import ScanResult, SuffixCount

RESULT = ScanResult("x", (SuffixCount(".py", 2),))


def test_reply_is_used():
    assert suggest_description(RESULT, FakeModelServer(replies=["A code folder."]))


def test_no_server_is_no_result():
    assert suggest_description(RESULT, None) is None


def test_reply_that_is_too_long_is_refused():
    assert suggest_description(RESULT, FakeModelServer(replies=["x" * 500])) is None


def test_failure_is_no_result():
    class Down(FakeModelServer):
        def chat(self, messages, **kwargs):
            raise ModelServerError("Model request failed: down.")

    assert suggest_description(RESULT, Down()) is None
```
