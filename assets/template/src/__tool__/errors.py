"""The errors of __tool__. Every failure that a user can meet is a subclass here."""

from __future__ import annotations

from stdkit.errors import ToolError


class __Tool__Error(ToolError):
    """A foreseen failure of __tool__."""


class __Tool__FolderError(__Tool__Error):
    """The path that was given is no folder."""
