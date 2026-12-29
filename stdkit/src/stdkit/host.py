"""The host context: the name of the application and the paths that follow from it.

Paths are computed here and created by the code that writes into them. `typer` is
imported for the type only, so that `stdkit.config` can be used without a front end.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING

import platformdirs

from .errors import ToolError

if TYPE_CHECKING:
    import typer


@dataclass(frozen=True)
class Host:
    name: str
    version: str
    config_file: Path
    state_dir: Path
    cache_dir: Path
    project_file: Path | None
    verbose: bool


def _find_project_file(name: str, start: Path) -> Path | None:
    for folder in (start, *start.parents):
        candidate = folder / f"{name}.toml"
        if candidate.is_file():
            return candidate
    return None


def make_host(name: str, *, project_config: bool = False, verbose: bool = False) -> Host:
    """Build the host object. The root callback and the tests call this."""
    try:
        tool_version = version(name)
    except PackageNotFoundError:
        tool_version = "0+unknown"
    return Host(
        name=name,
        version=tool_version,
        config_file=platformdirs.user_config_path(name) / "config.toml",
        state_dir=platformdirs.user_state_path(name),
        cache_dir=platformdirs.user_cache_path(name),
        project_file=_find_project_file(name, Path.cwd()) if project_config else None,
        verbose=verbose,
    )


def current(ctx: typer.Context) -> Host:
    """The object that the root callback stored. A mounted capability reads it the same way."""
    host = ctx.find_root().obj
    if not isinstance(host, Host):
        raise ToolError("The command has no host context. Build the root with stdkit.cli.root_app.")
    return host
