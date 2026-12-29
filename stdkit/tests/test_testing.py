from __future__ import annotations

import sys

import pytest
import typer

from stdkit import console
from stdkit.testing import FakeModelServer, assert_layers, invoke, layer_faults


@pytest.fixture
def package(tmp_path, monkeypatch):
    root = tmp_path / "pkg"
    (root / "tui").mkdir(parents=True)
    (root / "__init__.py").write_text("")
    (root / "tui" / "__init__.py").write_text("")
    (root / "render.py").write_text("import rich\n")
    (root / "cli.py").write_text("from . import render\nfrom .core import f\n")
    (root / "core.py").write_text("from stdkit.errors import ToolError\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    yield root
    for name in [n for n in sys.modules if n == "pkg" or n.startswith("pkg.")]:
        del sys.modules[name]


def test_clean_package_passes(package):
    assert_layers("pkg")


def test_core_with_a_front_end_library_fails(package):
    (package / "core.py").write_text("def f():\n    import rich\n")
    assert "the core imports rich" in layer_faults("pkg")[0]


def test_core_with_the_console_of_stdkit_fails(package):
    (package / "core.py").write_text("from stdkit import console\n")
    assert layer_faults("pkg")


def test_core_with_the_session_fails(package):
    (package / "core.py").write_text("from .session import x\n")
    assert "session" in layer_faults("pkg")[0]


def test_session_with_a_front_end_fails(package):
    (package / "session.py").write_text("from .render import x\n")
    assert layer_faults("pkg")


def test_cli_starts_a_front_end_inside_a_function(package):
    (package / "cli.py").write_text("def run():\n    from .tui import App\n")
    assert_layers("pkg")


def test_cli_with_a_front_end_at_module_level_fails(package):
    (package / "cli.py").write_text("from .tui import App\n")
    assert layer_faults("pkg")


def test_tui_with_the_cli_fails(package):
    (package / "tui" / "app.py").write_text("from ..cli import app\n")
    assert layer_faults("pkg")


def test_consoles_have_no_colour_in_a_test():
    # The consoles made at import keep the colour mode of the start; on a terminal
    # that leaked escape codes into captured output (rich 15).
    assert console.out.color_system is None
    assert console.err.color_system is None


def test_styled_output_of_a_command_is_plain():
    app = typer.Typer()

    @app.command()
    def show() -> None:
        console.out.print("[bold red]x[/bold red]")
        console.err.print("[italic]y[/italic]")

    result = invoke(app)
    assert (result.stdout, result.stderr) == ("x\n", "y\n")


def test_fake_model_server_records_calls():
    server = FakeModelServer(replies=["hello"])
    events = list(server.chat([], model="m"))
    assert events[0].text == "hello" and events[-1].type == "done"
    assert server.calls[0]["model"] == "m"
