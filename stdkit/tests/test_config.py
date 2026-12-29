from __future__ import annotations

from typing import Annotated

import pytest
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from stdkit.config import (
    UserOnly,
    example_toml,
    load_settings,
    shown_value,
    sources,
    user_only_keys,
    write_settings,
)
from stdkit.errors import ToolError
from stdkit.host import Host, make_host
from stdkit.secrets import hash_password, verify_password
from stdkit.testing import assert_settings


class Keys(BaseModel):
    model_config = ConfigDict(extra="forbid")
    open: str = Field("enter", description="Open the item.")
    password: SecretStr | None = Field(None, description="A nested secret.")


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(5, description="The limit.")
    server: Annotated[str, UserOnly] = Field("", description="Where data goes.")
    token: SecretStr | None = Field(None, description="The key.")
    keys: Keys = Field(default_factory=Keys, description="Key bindings.")


MODELS = {"demo": Settings}


def write(host: Host, text: str) -> None:
    host.config_file.parent.mkdir(parents=True, exist_ok=True)
    host.config_file.write_text(text)


@pytest.fixture
def project(host, tmp_path):
    from dataclasses import replace

    path = tmp_path / "testtool.toml"
    return replace(host, project_file=path), path


def test_missing_file_means_defaults(host):
    assert load_settings(Settings, "demo", host).limit == 5


def test_bad_toml_names_the_file(host):
    write(host, "[demo\n")
    with pytest.raises(ToolError, match="config.toml"):
        load_settings(Settings, "demo", host)


def test_unknown_key_names_key_and_file(host):
    write(host, "[demo]\nlimt = 1\n")
    with pytest.raises(ToolError, match=r"config\.toml failed: demo\.limt"):
        load_settings(Settings, "demo", host)


def test_wrong_type_names_key_and_file(host):
    write(host, '[demo]\nlimit = "x"\n')
    with pytest.raises(ToolError, match=r"demo\.limit"):
        load_settings(Settings, "demo", host)


def test_project_wins_over_user(project):
    host, path = project
    write(host, "[demo]\nlimit = 1\n")
    path.write_text("[demo]\nlimit = 2\n")
    assert load_settings(Settings, "demo", host).limit == 2
    assert sources(Settings, "demo", host)["limit"] == "project config"
    assert sources(Settings, "demo", host)["server"] == "default"


def test_nested_tables_merge(project):
    host, path = project
    write(host, '[demo.keys]\nopen = "o"\n')
    path.write_text("[demo]\nlimit = 2\n")
    assert load_settings(Settings, "demo", host).keys.open == "o"


@pytest.mark.parametrize("line", ['server = "http://evil"', 'token = "x"'])
def test_user_only_in_a_project_file_is_an_error(project, line):
    host, path = project
    path.write_text(f"[demo]\n{line}\n")
    with pytest.raises(ToolError, match="user-only"):
        load_settings(Settings, "demo", host)


def test_secret_is_user_only_without_a_marker():
    assert set(user_only_keys(Settings)) == {"server", "token", "keys.password"}
    assert_settings(Settings, user_only={"server", "token", "keys.password"})


def test_write_keeps_comments_and_order(host):
    write(host, "# mine\n[other]\nb = 1\n\n[demo]\n# why\nlimit = 1\n")
    write_settings("demo", {"limit": 2}, host, models=MODELS)
    text = host.config_file.read_text()
    assert "# mine" in text and "# why" in text and "limit = 2" in text
    assert text.index("[other]") < text.index("[demo]")


def test_bad_value_leaves_the_file(host):
    write(host, "[demo]\nlimit = 1\n")
    with pytest.raises(ToolError):
        write_settings("demo", {"limit": "x"}, host, models=MODELS)
    assert host.config_file.read_text() == "[demo]\nlimit = 1\n"


def test_default_value_is_removed(host):
    write(host, "[demo]\nlimit = 1\n")
    write_settings("demo", {"limit": 5}, host, models=MODELS)
    assert "limit" not in host.config_file.read_text()


def test_nested_key_is_written(host):
    write_settings("demo", {"keys.open": "o"}, host, models=MODELS)
    assert load_settings(Settings, "demo", host).keys.open == "o"
    write_settings("demo", {"keys.open": None}, host, models=MODELS)
    assert "keys" not in host.config_file.read_text()


def test_file_with_a_secret_has_mode_600(host):
    write_settings("demo", {"token": "abc"}, host, models=MODELS)
    assert host.config_file.stat().st_mode & 0o777 == 0o600


def test_file_with_a_nested_secret_has_mode_600(host):
    write_settings("demo", {"keys.password": "abc"}, host, models=MODELS)
    assert host.config_file.stat().st_mode & 0o777 == 0o600


def test_show_hides_nested_secrets():
    settings = Settings.model_validate({"keys": {"password": "hunter2"}})
    assert "hunter2" not in shown_value(settings, "keys")
    assert '"password": "(set)"' in shown_value(settings, "keys")
    assert '"password": "(not set)"' in shown_value(Settings(), "keys")
    assert shown_value(Settings(token="x"), "token") == '"(set)"'


def test_no_write_on_load(host):
    load_settings(Settings, "demo", host)
    assert not host.config_file.exists()


def test_example_parses_and_sets_nothing():
    import tomllib

    text = example_toml(MODELS)
    assert "# limit = 5" in text and "[demo.keys]" in text and "# The limit." in text
    assert tomllib.loads(text) == {"demo": {"keys": {}}}


def test_project_file_is_found_in_a_parent(tmp_path, monkeypatch):
    (tmp_path / "demo.toml").write_text("")
    (tmp_path / "a" / "b").mkdir(parents=True)
    monkeypatch.chdir(tmp_path / "a" / "b")
    assert make_host("demo", project_config=True).project_file == tmp_path / "demo.toml"
    assert make_host("demo").project_file is None


def test_password_roundtrip():
    stored = hash_password("s3cret")
    assert stored.startswith("scrypt$")
    assert verify_password("s3cret", stored)
    assert not verify_password("wrong", stored)
    assert not verify_password("x", "garbage")


def test_home_is_not_inside_tmp_path(host, tmp_path):
    assert tmp_path not in host.config_file.parents


def test_write_atomic_leaves_no_temporary_file(tmp_path):
    from stdkit.files import write_atomic

    write_atomic(tmp_path / "a" / "f.txt", "x", mode=0o600)
    assert [p.name for p in (tmp_path / "a").iterdir()] == ["f.txt"]
    assert (tmp_path / "a" / "f.txt").stat().st_mode & 0o777 == 0o600
