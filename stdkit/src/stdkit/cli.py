"""The root app: help options, --version, --verbose, the host context, the `config` group,
the mounting of capabilities and the command boundary. Holds no command of a capability."""

from __future__ import annotations

import copy
import logging
import sys
from importlib.metadata import entry_points
from typing import Annotated, Any

import typer
from typer.core import TyperGroup
from typer.main import get_group

from . import console
from .config import (
    example_toml,
    installed_settings,
    load_settings,
    parse_value,
    shown_value,
    sources,
    write_example,
    write_settings,
)
from .errors import ToolError
from .host import current, make_host

CAPABILITY_GROUP = "stdkit.capabilities"
INTERRUPTED = 130
_CONFIG = "config"


class _Boundary(TyperGroup):
    """Turns a foreseen failure into a message and an exit code, without a traceback.

    It sits on the group, not around `app()`, so that a test through Typer's CliRunner
    passes the same boundary as a real run. Mounting happens in `main`, not at import:
    two tools that mount each other would import each other without end (CAP-35).
    """

    typer_app: typer.Typer
    host_name: str
    mounts: bool = False

    def invoke(self, ctx: typer.Context) -> object:
        try:
            return super().invoke(ctx)
        except ToolError as e:
            console.error(str(e))
            if e.hint:
                console.hint(e.hint)
            raise typer.Exit(e.exit_code) from None
        except KeyboardInterrupt:
            raise typer.Exit(INTERRUPTED) from None

    def main(self, *args: Any, **kwargs: Any) -> Any:
        if self.mounts:
            try:
                self._mount_all()
            except ToolError as e:
                console.error(str(e))
                sys.exit(e.exit_code)
        return super().main(*args, **kwargs)

    def _mount_all(self) -> None:
        origins: dict[str, str] = {}
        for entry in entry_points(group=CAPABILITY_GROUP):
            source = entry.dist.name if entry.dist else entry.value
            if entry.name in origins and origins[entry.name] != source:
                raise ToolError(
                    f"Mounting {entry.name} failed: both {origins[entry.name]} and {source} "
                    "offer it."
                )
            origins[entry.name] = source
            try:
                capability = entry.load()
                if not isinstance(capability, typer.Typer):
                    raise TypeError(f"{entry.value} is not a Typer app")
            except Exception as e:  # noqa: BLE001 - any fault of a foreign module (CAP-31)
                console.warning(f"Mounting {entry.name} failed: {e}.")
                continue
            if capability is self.typer_app:
                continue
            if entry.name in self.commands:
                raise ToolError(
                    f"Mounting {entry.name} failed: {source} offers the name of a command "
                    f"of {self.host_name}."
                )
            command = get_group(_as_mounted(capability))
            command.name = entry.name
            self.add_command(command, entry.name)


def _as_mounted(capability: typer.Typer) -> typer.Typer:
    """A root app without what belongs to the root (CAP-36). A plain Typer app stays as it is."""
    if not isinstance(capability.info.cls, type) or not issubclass(capability.info.cls, _Boundary):
        return capability
    mounted = copy.copy(capability)
    mounted.info = copy.copy(capability.info)
    mounted.info.cls = TyperGroup
    mounted.registered_callback = None
    mounted.registered_groups = [
        group for group in capability.registered_groups if group.name != _CONFIG
    ]
    return mounted


def _config_app() -> typer.Typer:
    config = typer.Typer(no_args_is_help=True, help="Read and change the settings of this tool.")

    @config.command("path")
    def config_path(ctx: typer.Context) -> None:
        """Print the path of the user config file."""
        console.line(current(ctx).config_file)

    @config.command("show")
    def config_show(ctx: typer.Context) -> None:
        """Print the settings in effect, with the source of each value."""
        host = current(ctx)
        models = installed_settings()
        if not models:
            console.info(f"{host.name} has no settings.")
        for table, model in sorted(models.items()):
            values = load_settings(model, table, host)
            origin = sources(model, table, host)
            console.line(f"[{table}]")
            for key in type(values).model_fields:
                console.line(f"{key} = {shown_value(values, key)}  # {origin[key]}")

    @config.command("example")
    def config_example(ctx: typer.Context) -> None:
        """Print an example file for all installed capabilities."""
        models = installed_settings()
        if not models:
            console.info(f"{current(ctx).name} has no settings.")
        console.out.print(example_toml(models), markup=False, soft_wrap=True, end="")

    @config.command("init")
    def config_init(ctx: typer.Context) -> None:
        """Write the example file, when no file exists."""
        console.info(f"{write_example(current(ctx))} written.")

    @config.command("set", no_args_is_help=True)
    def config_set(
        ctx: typer.Context,
        key: Annotated[str, typer.Argument(help="The key, as <table>.<key>.")],
        value: Annotated[str, typer.Argument(help="The new value.")],
    ) -> None:
        """Change one value in the user config file."""
        table, _, name = key.partition(".")
        models = installed_settings()
        model = models.get(table)
        if model is None or not name:
            tables = ", ".join(sorted(models)) or "none"
            raise ToolError(f"Setting {key} failed: use <table>.<key>. Tables: {tables}.")
        written = write_settings(
            table, {name: parse_value(model, table, name, value)}, current(ctx), models=models
        )
        console.info(f"{key} written to {written}.")

    return config


def _show_version(ctx: typer.Context, value: bool) -> None:
    # At module level: under `from __future__ import annotations` Typer cannot resolve a
    # callback that is named in an annotation and defined inside a function (typer 0.27).
    if value:
        console.line(make_host(ctx.find_root().command.host_name).version)
        raise typer.Exit()


def root_app(name: str, *, help: str, project_config: bool = False) -> typer.Typer:
    """A Typer app that follows `cli.md`. A capability that is one tool adds commands to it."""
    group = type("_RootGroup", (_Boundary,), {"host_name": name})
    app = typer.Typer(
        name=name,
        help=help,
        cls=group,
        no_args_is_help=True,
        add_completion=False,
        pretty_exceptions_enable=False,
        context_settings={"help_option_names": ["-h", "--help"]},
    )
    group.typer_app = app

    @app.callback()
    def root(
        ctx: typer.Context,
        verbose: Annotated[
            bool, typer.Option("--verbose", "-v", help="Show log messages on stderr.")
        ] = False,
        version: Annotated[
            bool,
            typer.Option(
                "--version", callback=_show_version, is_eager=True, help="Print the version."
            ),
        ] = False,
    ) -> None:
        if verbose:
            logging.basicConfig(level=logging.DEBUG, format="%(name)s: %(message)s")
        ctx.obj = make_host(name, project_config=project_config, verbose=verbose)

    app.add_typer(_config_app(), name=_CONFIG, rich_help_panel="Settings")
    return app


def mount_capabilities(app: typer.Typer) -> None:
    """Mount the installed capabilities when the host starts. This call only marks the app."""
    group = app.info.cls
    if not isinstance(group, type) or not issubclass(group, _Boundary):
        raise TypeError("mount_capabilities needs an app from root_app")
    group.mounts = True
