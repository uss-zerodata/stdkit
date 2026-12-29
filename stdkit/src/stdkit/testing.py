"""The pytest plugin: fixtures and checks that every project needs.

It is registered through `pytest11`, so it is active wherever `stdkit` is installed.
"""

from __future__ import annotations

import ast
import importlib.util
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from unittest import mock

import pytest
import typer
from pydantic import BaseModel
from rich.console import Console
from typer.testing import CliRunner

from . import console
from .config import user_only_keys
from .host import Host, make_host

_FRONT_END_LIBRARIES = ("typer", "click", "rich", "textual", "fastapi", "starlette", "uvicorn")
_FRONT_END_STDKIT = ("stdkit.cli", "stdkit.console", "stdkit.tui", "stdkit.api")
_FRONT_ENDS = ("cli", "render", "tui", "api", "web")


@pytest.fixture(autouse=True)
def isolated_home(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """A private home for each test (TST-11).

    Beside `tmp_path`, not in it: a test that scans `tmp_path` must not find the config.
    """
    home = tmp_path_factory.mktemp("home")
    for variable in ("XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
        monkeypatch.setenv(variable, str(home / variable.lower()))
    return home


@pytest.fixture(autouse=True)
def plain_consoles(monkeypatch: pytest.MonkeyPatch) -> None:
    """Consoles without colour and style for each test.

    Rich fixes the colour mode when a Console is made (rich 15). This plugin imports
    `stdkit.console` before pytest captures output, so a run started on a terminal (a
    shell, or the Nix builder, whose stdout is a pty) wrote escape codes into the captured
    text, while the same run on a pipe did not. `NO_COLOR` would not help: it keeps bold.
    """
    monkeypatch.setattr(console, "out", Console(highlight=False, emoji=False, color_system=None))
    monkeypatch.setattr(
        console, "err", Console(stderr=True, highlight=False, emoji=False, color_system=None)
    )


@pytest.fixture
def host(isolated_home: Path) -> Host:
    return make_host("testtool")


@dataclass(frozen=True)
class Result:
    exit_code: int
    stdout: str
    stderr: str


def invoke(
    app: typer.Typer, *args: str, input: str | None = None, terminal: bool = False
) -> Result:
    """Run a command through the Typer app, with stdout and stderr apart (TST-22).

    `terminal=True` makes stdin count as a terminal, so that `console.confirm` asks and
    reads `input`. Without it a question fails, as it does in a pipe (CLI-51).
    """
    with mock.patch.object(console, "_stdin_is_terminal", lambda: terminal):
        result = CliRunner().invoke(app, list(args), input=input)
    return Result(result.exit_code, result.stdout, result.stderr)


def _layer(path: Path, root: Path) -> str:
    """`front end`, `session` or `core`, from the place of the file."""
    parts = path.relative_to(root).with_suffix("").parts
    if any(part in _FRONT_ENDS for part in parts):
        return "front end"
    return "session" if parts[-1] == "session" else "core"


def _imports(tree: ast.AST, module: str) -> Iterator[tuple[str, int, bool]]:
    """Each imported module with its line, and whether the import is inside a function."""

    def walk(node: ast.AST, nested: bool) -> Iterator[tuple[str, int, bool]]:
        for child in ast.iter_child_nodes(node):
            inner = nested or isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef)
            if isinstance(child, ast.Import):
                for alias in child.names:
                    yield alias.name, child.lineno, nested
            elif isinstance(child, ast.ImportFrom):
                base = child.module or ""
                if child.level:
                    anchor = module.split(".")[: -child.level]
                    base = ".".join([*anchor, base] if base else anchor)
                yield base, child.lineno, nested
                for alias in child.names:
                    yield f"{base}.{alias.name}", child.lineno, nested
            yield from walk(child, inner)

    yield from walk(tree, False)


def _is_under(name: str, roots: tuple[str, ...]) -> bool:
    return any(name == root or name.startswith(f"{root}.") for root in roots)


def layer_faults(package: str) -> list[str]:
    """The imports of a package that break ARC-1 or ARC-2."""
    spec = importlib.util.find_spec(package)
    if spec is None or not spec.submodule_search_locations:
        raise ValueError(f"{package} is not a package")
    root = Path(next(iter(spec.submodule_search_locations)))
    faults: list[str] = []
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root).with_suffix("")
        parts = relative.parts[:-1] if relative.name == "__init__" else relative.parts
        module = ".".join((package, *parts))
        if relative.name == "__init__":
            module += ".__init__"
        layer = _layer(path, root)
        for name, line, nested in _imports(ast.parse(path.read_text()), module):
            where = f"{path.relative_to(root.parent)}:{line}"
            own = name.split(".")[1:] if name.startswith(f"{package}.") else []
            if layer != "front end":
                banned = _is_under(name, _FRONT_END_LIBRARIES + _FRONT_END_STDKIT)
                if banned or any(part in _FRONT_ENDS for part in own):
                    faults.append(f"{where}: the {layer} imports {name}")
                elif layer == "core" and "session" in own:
                    faults.append(f"{where}: the core imports the session")
                continue
            # The command that starts a front end imports it inside the function (TUI-1).
            starts_it = relative.name == "cli" and nested
            mine = next((part for part in relative.parts if part in _FRONT_ENDS), "")
            other = {part for part in own if part in _FRONT_ENDS} - {mine}
            if mine == "cli":
                other.discard("render")
            if other and not starts_it:
                faults.append(f"{where}: the front end {mine} imports {sorted(other)[0]}")
    return faults


def assert_layers(package: str) -> None:
    """Fail when a core or session module imports a front end, or a front end another (ARC-5)."""
    faults = layer_faults(package)
    assert not faults, "\n".join(faults)


def assert_settings(model: type[BaseModel], *, user_only: set[str] = frozenset()) -> None:
    """Prove CFG-10 for a model, and pin the list of user-only keys (TST-21, CFG-21)."""
    assert model.model_config.get("extra") == "forbid", "CFG-10: extra must be forbid"
    model()  # every field has a default
    undescribed = [k for k, f in model.model_fields.items() if not f.description]
    assert not undescribed, f"CFG-10: no description: {undescribed}"
    assert set(user_only_keys(model)) == set(user_only), "CFG-21: the user-only keys changed"


@dataclass
class FakeModelServer:
    """A ModelServer with scripted replies. It records its calls (LLM-4)."""

    replies: list[str] = field(default_factory=list)
    available: list[str] = field(default_factory=lambda: ["fake"])
    calls: list[dict[str, object]] = field(default_factory=list)
    cancelled: bool = False

    def models(self) -> list[str]:
        return list(self.available)

    def chat(self, messages, *, model=None, tools=None, max_tokens=None):
        from .models import Event

        self.calls.append({"messages": messages, "model": model, "tools": tools})
        yield Event(type="text", text=self.replies.pop(0) if self.replies else "")
        yield Event(type="done")

    def complete(self, prefix, suffix="", *, model=None, max_tokens=None):
        self.calls.append({"prefix": prefix, "suffix": suffix, "model": model})
        yield self.replies.pop(0) if self.replies else ""

    def cancel(self) -> None:
        self.cancelled = True
