"""The base error of all tools. Imports nothing, so that any core module can use it."""

from __future__ import annotations


class ToolError(Exception):
    """A foreseen failure. The message is one that a user can act on."""

    exit_code: int = 1
    hint: str | None = None

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        super().__init__(message)
        if hint is not None:
            self.hint = hint
