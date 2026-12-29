"""The command line of __tool__. It translates arguments into calls of the core (ARC-4)."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from stdkit import console
from stdkit.cli import mount_capabilities, root_app
from stdkit.config import load_settings
from stdkit.host import current

from . import render, texts
from .config import Settings
from .scan import scan_folder

app = root_app("__tool__", help=texts.HELP, project_config=True)


@app.command(no_args_is_help=True)
def scan(
    ctx: typer.Context,
    folder: Annotated[Path, typer.Argument(help="The folder to scan.")],
    as_json: Annotated[bool, typer.Option("--json", help="Print the result as JSON.")] = False,
) -> None:
    """Count the files of a folder by suffix."""
    settings = load_settings(Settings, "__tool__", current(ctx))
    result = scan_folder(folder, include_hidden=settings.include_hidden)
    if as_json:
        console.line(render.as_json(result))
    else:
        render.show_scan(result)


mount_capabilities(app)
