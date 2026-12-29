from __future__ import annotations

import json

import httpx
import pytest
from pydantic import SecretStr

from stdkit.config import user_only_keys
from stdkit.models import (
    Message,
    ModelServerError,
    ModelServerSettings,
    Provider,
    Tool,
    connect,
)


def server(handler, provider=Provider.OLLAMA, **extra):
    settings = ModelServerSettings(provider=provider, base_url="http://model", model="m", **extra)
    return connect(settings, transport=httpx.MockTransport(handler))


MESSAGES = [Message("user", "hi")]


def test_no_address_means_no_server():
    assert connect(ModelServerSettings()) is None


def test_address_and_key_are_user_only():
    assert set(user_only_keys(ModelServerSettings)) == {"base_url", "api_key"}


def test_ollama_chat_streams_text_and_tool_calls():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        lines = [
            {"message": {"content": "he"}},
            {"message": {"tool_calls": [{"function": {"name": "t", "arguments": {"a": 1}}}]}},
            {"done": True},
        ]
        return httpx.Response(200, text="\n".join(json.dumps(item) for item in lines))

    events = list(server(handler).chat(MESSAGES, tools=[Tool("t", "d")], max_tokens=9))
    assert [event.type for event in events] == ["text", "tool_call", "done"]
    assert events[1].arguments == {"a": 1}
    assert seen["options"]["num_predict"] == 9


def test_openai_chat_joins_tool_call_parts_and_sends_the_key():
    def handler(request):
        assert request.headers["authorization"] == "Bearer k"
        parts = [
            {"choices": [{"delta": {"content": "hi"}}]},
            {
                "choices": [
                    {
                        "delta": {
                            "tool_calls": [
                                {"index": 0, "function": {"name": "t", "arguments": '{"a"'}}
                            ]
                        }
                    }
                ]
            },
            {
                "choices": [
                    {"delta": {"tool_calls": [{"index": 0, "function": {"arguments": ": 1}"}}]}}
                ]
            },
        ]
        body = "\n\n".join(f"data: {json.dumps(p)}" for p in parts) + "\n\ndata: [DONE]\n\n"
        return httpx.Response(200, text=body)

    events = list(server(handler, Provider.OPENAI, api_key=SecretStr("k")).chat(MESSAGES))
    assert [event.type for event in events] == ["text", "tool_call", "done"]
    assert events[1].arguments == {"a": 1}


def test_complete_yields_text():
    handler = lambda _: httpx.Response(200, text=json.dumps({"response": "x"}))  # noqa: E731
    assert list(server(handler).complete("a", "b")) == ["x"]


def test_models_lists_names():
    handler = lambda _: httpx.Response(200, json={"models": [{"name": "a"}]})  # noqa: E731
    assert server(handler).models() == ["a"]


def test_failure_is_a_model_server_error_with_the_cause():
    handler = lambda _: httpx.Response(500)  # noqa: E731
    with pytest.raises(ModelServerError, match="500"):
        list(server(handler).chat(MESSAGES))


def test_no_model_named_is_an_error():
    settings = ModelServerSettings(base_url="http://model")
    client = connect(settings, transport=httpx.MockTransport(lambda _: httpx.Response(200)))
    with pytest.raises(ModelServerError, match="no model"):
        list(client.chat(MESSAGES))
