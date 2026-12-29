"""The model server protocol and its implementations.

Owns all network access to a model server. It holds no prompt and no failure policy: a
failed call is a ModelServerError, and the capability applies its policy (LLM-20).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, Annotated, Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from .config import UserOnly
from .errors import ToolError

if TYPE_CHECKING:
    import httpx

# A limit that holds when a caller names none (LLM-23).
DEFAULT_MAX_TOKENS = 2048
_SSE_DATA = "data: "
_SSE_DONE = "[DONE]"


class Provider(StrEnum):
    OLLAMA = "ollama"
    OPENAI = "openai"


class ModelServerSettings(BaseModel):
    """The table [model_server]."""

    model_config = ConfigDict(extra="forbid")

    provider: Provider = Field(Provider.OLLAMA, description="The API that the server speaks.")
    base_url: Annotated[str, UserOnly] = Field(
        "", description="The address of the server. All text of a request is sent there."
    )
    api_key: SecretStr | None = Field(None, description="The key for the server, if it asks.")
    model: str = Field("", description="The model for a request that names none.")
    timeout_s: float = Field(60, description="The time limit of a request, in seconds.")


class ModelServerError(ToolError):
    """A call to the model server failed."""


@dataclass(frozen=True)
class Message:
    role: Literal["system", "user", "assistant", "tool"]
    content: str


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Event:
    type: Literal["text", "tool_call", "done", "error"]
    text: str = ""
    tool: str = ""
    arguments: dict[str, Any] = field(default_factory=dict)


class ModelServer(Protocol):
    def models(self) -> list[str]: ...

    def chat(
        self,
        messages: list[Message],
        *,
        model: str | None = None,
        tools: list[Tool] | None = None,
        max_tokens: int | None = None,
    ) -> Iterator[Event]: ...

    def complete(
        self,
        prefix: str,
        suffix: str = "",
        *,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> Iterator[str]: ...

    def cancel(self) -> None: ...


def _tool_schema(tool: Tool) -> dict[str, Any]:
    function = {"name": tool.name, "description": tool.description, "parameters": tool.parameters}
    return {"type": "function", "function": function}


class _Http:
    """The connection: time limit, key, streaming, and cancel by closing the response."""

    def __init__(self, settings: ModelServerSettings, transport: Any = None) -> None:
        import httpx

        headers = {}
        if settings.api_key is not None:
            headers["Authorization"] = f"Bearer {settings.api_key.get_secret_value()}"
        self.default_model = settings.model
        self._client = httpx.Client(
            base_url=settings.base_url,
            headers=headers,
            timeout=settings.timeout_s,
            transport=transport,
        )
        self._live: httpx.Response | None = None

    def _model(self, model: str | None) -> str:
        name = model or self.default_model
        if not name:
            raise ModelServerError("Model request failed: no model is named.")
        return name

    def _get(self, path: str) -> dict[str, Any]:
        import httpx

        try:
            response = self._client.get(path)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as e:
            raise ModelServerError(f"Model request failed: {e}.") from None

    def _lines(self, path: str, body: dict[str, Any]) -> Iterator[str]:
        import httpx

        try:
            with self._client.stream("POST", path, json=body) as response:
                self._live = response
                response.raise_for_status()
                yield from response.iter_lines()
        except httpx.StreamClosed:
            return  # the user cancelled (LLM-21)
        except httpx.HTTPError as e:
            raise ModelServerError(f"Model request failed: {e}.") from None
        finally:
            self._live = None

    def cancel(self) -> None:
        if self._live is not None:
            self._live.close()


class _Ollama(_Http):
    def models(self) -> list[str]:
        return [item["name"] for item in self._get("/api/tags").get("models", [])]

    def chat(self, messages, *, model=None, tools=None, max_tokens=None):
        body: dict[str, Any] = {
            "model": self._model(model),
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "options": {"num_predict": max_tokens or DEFAULT_MAX_TOKENS},
        }
        if tools:
            body["tools"] = [_tool_schema(tool) for tool in tools]
        for line in self._lines("/api/chat", body):
            data = json.loads(line)
            message = data.get("message", {})
            if message.get("content"):
                yield Event(type="text", text=message["content"])
            for call in message.get("tool_calls", []):
                function = call["function"]
                yield Event(
                    type="tool_call", tool=function["name"], arguments=function["arguments"]
                )
            if data.get("done"):
                yield Event(type="done")

    def complete(self, prefix, suffix="", *, model=None, max_tokens=None):
        body: dict[str, Any] = {
            "model": self._model(model),
            "prompt": prefix,
            "options": {"num_predict": max_tokens or DEFAULT_MAX_TOKENS},
        }
        if suffix:
            body["suffix"] = suffix
        for line in self._lines("/api/generate", body):
            if text := json.loads(line).get("response"):
                yield text


class _OpenAi(_Http):
    def models(self) -> list[str]:
        return [item["id"] for item in self._get("/v1/models").get("data", [])]

    def _events(self, path: str, body: dict[str, Any]) -> Iterator[dict[str, Any]]:
        for line in self._lines(path, body):
            if line.startswith(_SSE_DATA) and line != _SSE_DATA + _SSE_DONE:
                yield json.loads(line.removeprefix(_SSE_DATA))

    def chat(self, messages, *, model=None, tools=None, max_tokens=None):
        body: dict[str, Any] = {
            "model": self._model(model),
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "max_tokens": max_tokens or DEFAULT_MAX_TOKENS,
            "stream": True,
        }
        if tools:
            body["tools"] = [_tool_schema(tool) for tool in tools]
        calls: dict[int, dict[str, str]] = {}
        for data in self._events("/v1/chat/completions", body):
            for choice in data.get("choices", []):
                delta = choice.get("delta", {})
                if delta.get("content"):
                    yield Event(type="text", text=delta["content"])
                for part in delta.get("tool_calls", []):
                    call = calls.setdefault(part.get("index", 0), {"name": "", "arguments": ""})
                    function = part.get("function", {})
                    call["name"] += function.get("name") or ""
                    call["arguments"] += function.get("arguments") or ""
        for call in calls.values():
            try:
                arguments = json.loads(call["arguments"] or "{}")
            except ValueError:
                yield Event(type="error", text=f"Tool call {call['name']} is not valid JSON.")
                continue
            yield Event(type="tool_call", tool=call["name"], arguments=arguments)
        yield Event(type="done")

    def complete(self, prefix, suffix="", *, model=None, max_tokens=None):
        body: dict[str, Any] = {
            "model": self._model(model),
            "prompt": prefix,
            "max_tokens": max_tokens or DEFAULT_MAX_TOKENS,
            "stream": True,
        }
        if suffix:
            body["suffix"] = suffix
        for data in self._events("/v1/completions", body):
            for choice in data.get("choices", []):
                if choice.get("text"):
                    yield choice["text"]


_IMPLEMENTATIONS = {Provider.OLLAMA: _Ollama, Provider.OPENAI: _OpenAi}


def connect(settings: ModelServerSettings, *, transport: Any = None) -> ModelServer | None:
    """The server of the settings, or None when no server is configured (LLM-14)."""
    if not settings.base_url:
        return None
    return _IMPLEMENTATIONS[settings.provider](settings, transport)
