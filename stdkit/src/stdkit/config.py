"""Loading, layers and writing of config files.

Owns all access to config files. It holds no setting of a capability, and it imports no
front end library, because the `config.py` of a core needs `UserOnly`.
"""

from __future__ import annotations

import json
import logging
import tomllib
from enum import Enum
from importlib.metadata import entry_points
from pathlib import Path
from types import UnionType
from typing import Any, Union, get_args, get_origin

import tomlkit
from pydantic import BaseModel, SecretStr, TypeAdapter, ValidationError
from pydantic.fields import FieldInfo

from .errors import ToolError
from .files import write_atomic
from .host import Host

log = logging.getLogger(__name__)

SETTINGS_GROUP = "stdkit.settings"
_SECRET_FILE_MODE = 0o600
_NEW_FILE_MODE = 0o644


class _UserOnly:
    """Marker: the value decides where data goes or who connects (CFG-21)."""

    def __repr__(self) -> str:
        return "UserOnly"


UserOnly: Any = _UserOnly()


def _mentions(annotation: object, wanted: type) -> bool:
    if annotation is wanted:
        return True
    if get_origin(annotation) in (Union, UnionType):
        return any(_mentions(arg, wanted) for arg in get_args(annotation))
    return False


def _nested(field: FieldInfo) -> type[BaseModel] | None:
    annotation = field.annotation
    candidates = get_args(annotation) if get_origin(annotation) else (annotation,)
    for item in candidates:
        if isinstance(item, type) and issubclass(item, BaseModel):
            return item
    return None


def is_secret(field: FieldInfo) -> bool:
    return _mentions(field.annotation, SecretStr)


def is_user_only(field: FieldInfo) -> bool:
    """A secret is user-only without a marker (CFG-40)."""
    return is_secret(field) or any(isinstance(item, _UserOnly) for item in field.metadata)


def user_only_keys(model: type[BaseModel], prefix: str = "") -> list[str]:
    """The dotted keys of a model that a project config cannot set."""
    keys: list[str] = []
    for name, field in model.model_fields.items():
        if is_user_only(field):
            keys.append(prefix + name)
        elif sub := _nested(field):
            keys.extend(user_only_keys(sub, f"{prefix}{name}."))
    return keys


def _read(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    try:
        return tomllib.loads(path.read_text())
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise ToolError(f"Reading {path} failed: {e}.") from None


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _table_of(data: dict[str, Any], table: str, path: Path | None) -> dict[str, Any]:
    value = data.get(table, {})
    if not isinstance(value, dict):
        raise ToolError(f"Reading {path} failed: {table} must be a table.")
    return value


def _lookup(data: dict[str, Any], dotted: str) -> tuple[bool, Any]:
    node: Any = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return False, None
        node = node[part]
    return True, node


def _layers(
    model: type[BaseModel], table: str, host: Host
) -> tuple[dict[str, Any], dict[str, Any]]:
    user = _table_of(_read(host.config_file), table, host.config_file)
    project = _table_of(_read(host.project_file), table, host.project_file)
    for key in user_only_keys(model):
        if _lookup(project, key)[0]:
            raise ToolError(
                f"Reading {host.project_file} failed: {table}.{key} is a user-only setting. "
                f"Move it to {host.config_file}."
            )
    return user, project


def load_settings[S: BaseModel](model: type[S], table: str, host: Host) -> S:
    """Merge default, user config and project config. A fault names the key and the file."""
    user, project = _layers(model, table, host)
    try:
        return model.model_validate(_merge(user, project))
    except ValidationError as e:
        first = e.errors()[0]
        key = ".".join(str(part) for part in first["loc"])
        path = host.project_file if _lookup(project, key)[0] else host.config_file
        raise ToolError(f"Reading {path} failed: {table}.{key}: {first['msg']}.") from None


def sources(model: type[BaseModel], table: str, host: Host) -> dict[str, str]:
    """Per key of the model: where its value came from (CFG-22)."""
    user, project = _layers(model, table, host)
    result: dict[str, str] = {}
    for key in model.model_fields:
        if key in project:
            result[key] = "project config"
        elif key in user:
            result[key] = "user config"
        else:
            result[key] = "default"
    return result


def _field(model: type[BaseModel], dotted: str) -> FieldInfo | None:
    head, _, rest = dotted.partition(".")
    field = model.model_fields.get(head)
    if field is None or not rest:
        return field
    sub = _nested(field)
    return _field(sub, rest) if sub else None


def _plain(value: Any) -> Any:
    """A value that TOML can hold."""
    if isinstance(value, SecretStr):
        return value.get_secret_value()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, BaseModel):
        return {k: _plain(v) for k, v in value.model_dump().items()}
    if isinstance(value, dict):
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple | set):
        return [_plain(v) for v in value]
    return value


def parse_value(model: type[BaseModel], table: str, key: str, text: str) -> Any:
    """Turn the text of `config set` into a value of the type of the field."""
    field = _field(model, key)
    if field is None:
        known = ", ".join(sorted(model.model_fields))
        raise ToolError(f"Setting {table}.{key} failed: no such key. Keys: {known}.")
    adapter: TypeAdapter[Any] = TypeAdapter(field.annotation)
    try:
        return _plain(adapter.validate_strings(text))
    except ValidationError:
        pass
    try:
        return _plain(adapter.validate_json(text))
    except ValidationError as e:
        # The message only: the input of a secret must not reach the output (CFG-42).
        reason = e.errors(include_input=False, include_url=False)[0]["msg"]
        raise ToolError(f"Setting {table}.{key} failed: {reason}.") from None


def _set(node: Any, parts: list[str], value: Any) -> None:
    head, *rest = parts
    if rest:
        if head not in node:
            if value is None:
                return
            node[head] = tomlkit.table()
        _set(node[head], rest, value)
        if not node[head]:
            del node[head]
    elif value is None:
        node.pop(head, None)
    else:
        node[head] = value


def _model_holds_secret(data: Any, model: type[BaseModel]) -> bool:
    if not isinstance(data, dict):
        return False
    for name, field in model.model_fields.items():
        if is_secret(field) and data.get(name) not in (None, ""):
            return True
        sub = _nested(field)
        if sub is not None and _model_holds_secret(data.get(name), sub):
            return True
    return False


def _holds_secret(document: dict[str, Any], models: dict[str, type[BaseModel]]) -> bool:
    """True when a key of any table, also in a nested table, holds a secret (CFG-42)."""
    return any(_model_holds_secret(document.get(t, {}), m) for t, m in models.items())


def write_settings(
    table: str,
    values: dict[str, object | None],
    host: Host,
    *,
    models: dict[str, type[BaseModel]] | None = None,
) -> Path:
    """Change keys of one table. `None` removes a key. One bad value leaves the file as it was."""
    known = installed_settings() if models is None else models
    model = known.get(table)
    if model is None:
        names = ", ".join(sorted(known)) or "none"
        raise ToolError(f"Setting {table} failed: no such table. Tables: {names}.")
    path = host.config_file
    try:
        document = tomlkit.parse(path.read_text()) if path.exists() else tomlkit.document()
    except (OSError, UnicodeDecodeError, tomlkit.exceptions.TOMLKitError) as e:
        raise ToolError(f"Reading {path} failed: {e}.") from None
    if table not in document:
        document[table] = tomlkit.table()
    defaults = model().model_dump()
    for key, value in values.items():
        if _field(model, key) is None:
            raise ToolError(f"Setting {table}.{key} failed: no such key.")
        known_default, default = _lookup(defaults, key)
        is_default = known_default and _plain(default) == value
        _set(document[table], key.split("."), None if is_default else value)
    plain = document.unwrap()
    try:
        model.model_validate(plain.get(table, {}))
    except ValidationError as e:
        first = e.errors(include_input=False, include_url=False)[0]
        key = ".".join(str(part) for part in first["loc"])
        raise ToolError(f"Setting {table}.{key} failed: {first['msg']}.") from None
    if not document[table]:
        del document[table]
    secret = _holds_secret(plain, known)
    mode = path.stat().st_mode & 0o777 if path.exists() else _NEW_FILE_MODE
    write_atomic(path, tomlkit.dumps(document), mode=_SECRET_FILE_MODE if secret else mode)
    return path


def _toml_line(key: str, value: Any) -> str:
    if value is None:
        return f"# {key} ="
    return "# " + tomlkit.dumps({key: _plain(value)}).strip()


def _example_table(name: str, model: type[BaseModel]) -> list[str]:
    lines = [f"[{name}]"]
    subtables: list[str] = []
    for key, field in model.model_fields.items():
        if (sub := _nested(field)) is not None:
            subtables.extend(["", *_example_table(f"{name}.{key}", sub)])
            continue
        if field.description:
            lines.append(f"# {field.description}")
        if is_user_only(field):
            lines.append("# User config only.")
        default = "" if is_secret(field) else field.get_default(call_default_factory=True)
        lines.append(_toml_line(key, default))
    return lines + subtables


def example_toml(models: dict[str, type[BaseModel]]) -> str:
    """The example file. It is generated from the models and sets nothing (CFG-13)."""
    tables = ["\n".join(_example_table(name, model)) for name, model in sorted(models.items())]
    return "\n\n".join(tables) + "\n" if tables else ""


def write_example(host: Host) -> Path:
    """`config init`: write the example file, once."""
    path = host.config_file
    models = installed_settings()
    if not models:
        raise ToolError(f"Writing {path} failed: {host.name} has no settings.")
    if path.exists():
        raise ToolError(f"Writing {path} failed: the file exists.", hint="Edit it, or remove it.")
    write_atomic(path, example_toml(models), mode=_NEW_FILE_MODE)
    return path


def installed_settings() -> dict[str, type[BaseModel]]:
    """The settings models of the group `stdkit.settings`. A faulty entry costs one warning."""
    found: dict[str, type[BaseModel]] = {}
    for entry in entry_points(group=SETTINGS_GROUP):
        try:
            found[entry.name] = entry.load()
        except Exception as e:  # noqa: BLE001 - any fault of a foreign module (CAP-31)
            log.warning("settings of %s cannot be loaded: %s", entry.name, e)
    return found


def _hidden(value: Any) -> Any:
    """The value for display: every secret, also in a nested model, only says whether it is set."""
    if isinstance(value, SecretStr):
        return "(set)" if value.get_secret_value() else "(not set)"
    if isinstance(value, BaseModel):
        return {
            name: "(not set)"
            if is_secret(field) and getattr(value, name) is None
            else _hidden(getattr(value, name))
            for name, field in type(value).model_fields.items()
        }
    if isinstance(value, dict):
        return {k: _hidden(v) for k, v in value.items()}
    if isinstance(value, list | tuple | set):
        return [_hidden(v) for v in value]
    return _plain(value)


def shown_value(model: BaseModel, key: str) -> str:
    """The text of a value in `config show`. A secret shows only whether it is set (CFG-42)."""
    value = getattr(model, key)
    if is_secret(type(model).model_fields[key]):
        return '"(set)"' if value else '"(not set)"'
    return json.dumps(_hidden(value), default=str)
