from __future__ import annotations

from importlib import metadata
from typing import Annotated

import pytest
import typer
from pydantic import BaseModel, ConfigDict, Field

import stdkit.cli
from stdkit import config as stdconfig
from stdkit.cli import mount_capabilities, root_app
from stdkit.errors import ToolError
from stdkit.host import current
from stdkit.testing import invoke


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(5, description="The limit.")


def make_app() -> typer.Typer:
    app = root_app("demo", help="A demo.")

    @app.command(no_args_is_help=True)
    def scan(
        ctx: typer.Context, target: Annotated[str, typer.Argument(help="What to scan.")]
    ) -> None:
        """Scan a target."""
        if target == "bad":
            raise ToolError("Scan failed: bad target.", hint="Use another target.")
        if target == "stop":
            raise KeyboardInterrupt
        print(current(ctx).name)

    return app


class FakeEntry:
    def __init__(self, name, loaded, source="other"):
        self.name, self._loaded, self.value = name, loaded, f"{name}.cli:app"
        self.dist = type("D", (), {"name": source})

    def load(self):
        if isinstance(self._loaded, Exception):
            raise self._loaded
        return self._loaded


def entries(monkeypatch, *items):
    monkeypatch.setattr(stdkit.cli, "entry_points", lambda group: items)


def test_help_on_both_spellings_and_with_no_command():
    app = make_app()
    assert "scan" in invoke(app, "-h").stdout
    assert "scan" in invoke(app, "--help").stdout
    assert "Scan a target" in invoke(app, "scan", "-h").stdout
    assert "Usage" in (lambda r: r.stdout + r.stderr)(invoke(app))
    assert "Usage" in (lambda r: r.stdout + r.stderr)(invoke(app, "scan"))


def test_tool_error_is_a_message_and_exit_1():
    result = invoke(make_app(), "scan", "bad")
    assert result.exit_code == 1
    assert result.stderr == "error: Scan failed: bad target.\nhint: Use another target.\n"
    assert result.stdout == ""


def test_interrupt_exits_130_without_a_traceback():
    result = invoke(make_app(), "scan", "stop")
    assert result.exit_code == 130
    assert "Traceback" not in result.stderr


def test_wrong_command_line_exits_2():
    assert invoke(make_app(), "scan", "a", "b").exit_code == 2
    assert invoke(make_app(), "nope").exit_code == 2


def test_version_prints_to_stdout():
    result = invoke(make_app(), "--version")
    assert result.exit_code == 0
    assert result.stdout.strip()


def test_host_reaches_the_command():
    assert invoke(make_app(), "scan", "x").stdout == "demo\n"


def test_mounted_capability_shares_the_host_and_loses_the_root_parts(monkeypatch):
    entries(monkeypatch, FakeEntry("other", make_app()))
    host = root_app("host", help="The host.")
    mount_capabilities(host)
    assert invoke(host, "other", "scan", "x").stdout == "host\n"
    text = invoke(host, "other", "-h").stdout
    assert "scan" in text
    assert "--version" not in text
    assert "config" not in text


def test_plain_app_with_one_command_keeps_its_group(monkeypatch):
    plain = typer.Typer()

    @plain.command()
    def run() -> None:
        print("ran")

    entries(monkeypatch, FakeEntry("other", plain))
    host = root_app("host", help="The host.")
    mount_capabilities(host)
    assert invoke(host, "other", "run").stdout == "ran\n"


def test_error_in_a_mounted_capability_passes_the_boundary(monkeypatch):
    entries(monkeypatch, FakeEntry("other", make_app()))
    host = root_app("host", help="The host.")
    mount_capabilities(host)
    assert invoke(host, "other", "scan", "bad").exit_code == 1


def test_mount_at_import_loads_nothing(monkeypatch):
    def fail(group):
        raise AssertionError("loaded at import")

    monkeypatch.setattr(stdkit.cli, "entry_points", fail)
    mount_capabilities(root_app("host", help="The host."))


def test_host_skips_its_own_entry(monkeypatch):
    app = make_app()
    entries(monkeypatch, FakeEntry("demo", app))
    mount_capabilities(app)
    assert invoke(app, "scan", "x").exit_code == 0


def test_capability_that_cannot_load_does_not_stop_the_host(monkeypatch):
    entries(monkeypatch, FakeEntry("broken", ImportError("no module x")))
    host = make_app()
    mount_capabilities(host)
    result = invoke(host, "scan", "x")
    assert result.exit_code == 0
    assert "warning: Mounting broken failed: no module x." in result.stderr


def test_two_capabilities_with_one_name_fail_and_name_both(monkeypatch):
    entries(monkeypatch, FakeEntry("x", make_app(), "one"), FakeEntry("x", make_app(), "two"))
    host = make_app()
    mount_capabilities(host)
    result = invoke(host, "scan", "x")
    assert result.exit_code == 1
    assert "one" in result.stderr and "two" in result.stderr


def test_capability_with_the_name_of_a_command_fails(monkeypatch):
    entries(monkeypatch, FakeEntry("scan", make_app()))
    host = make_app()
    mount_capabilities(host)
    assert invoke(host, "scan", "x").exit_code == 1


@pytest.fixture
def settings(monkeypatch):
    monkeypatch.setattr(stdkit.cli, "installed_settings", lambda: {"demo": Settings})
    monkeypatch.setattr(stdconfig, "installed_settings", lambda: {"demo": Settings})


def test_config_group(settings, isolated_home):
    app = make_app()
    path = invoke(app, "config", "path").stdout.strip()
    assert path.endswith("demo/config.toml")
    assert "limit = 5  # default" in invoke(app, "config", "show").stdout
    assert "# limit = 5" in invoke(app, "config", "example").stdout
    assert invoke(app, "config", "init").exit_code == 0
    assert invoke(app, "config", "init").exit_code == 1
    assert invoke(app, "config", "set", "demo.limit", "7").exit_code == 0
    assert "limit = 7  # user config" in invoke(app, "config", "show").stdout
    bad = invoke(app, "config", "set", "demo.limit", "many")
    assert bad.exit_code == 1 and "demo.limit" in bad.stderr
    assert invoke(app, "config", "set", "nope.limit", "1").exit_code == 1


def test_metadata_is_available():
    assert metadata.version("stdkit")


def test_tool_without_settings_says_so(monkeypatch, isolated_home):
    monkeypatch.setattr(stdkit.cli, "installed_settings", lambda: {})
    monkeypatch.setattr(stdconfig, "installed_settings", lambda: {})
    app = make_app()
    assert "demo has no settings." in invoke(app, "config", "show").stderr
    assert "demo has no settings." in invoke(app, "config", "example").stderr
    result = invoke(app, "config", "init")
    assert result.exit_code == 1
    assert not (isolated_home / "config").exists()
