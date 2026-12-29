from __future__ import annotations

import json
from pathlib import Path

from stdkit.testing import invoke

from __tool__.cli import app


def test_scan_prints_results_on_stdout_only(tmp_path: Path):
    (tmp_path / "a.py").touch()
    result = invoke(app, "scan", str(tmp_path))
    assert result.exit_code == 0
    assert ".py" in result.stdout
    assert result.stderr == ""


def test_json_is_one_document(tmp_path: Path):
    (tmp_path / "a.py").touch()
    document = json.loads(invoke(app, "scan", str(tmp_path), "--json").stdout)
    assert document["counts"] == [{"suffix": ".py", "files": 1}]


def test_failure_is_a_message_and_exit_1(tmp_path: Path):
    result = invoke(app, "scan", str(tmp_path / "nope"))
    assert result.exit_code == 1
    assert result.stderr.startswith("error: Scan failed:")
    assert result.stdout == ""


def test_no_arguments_show_help():
    result = invoke(app, "scan")
    assert "Usage" in result.stdout + result.stderr


def test_setting_reaches_the_command(tmp_path: Path):
    (tmp_path / ".x").touch()
    assert invoke(app, "config", "set", "__tool__.include_hidden", "true").exit_code == 0
    assert "(none)" in invoke(app, "scan", str(tmp_path)).stdout
