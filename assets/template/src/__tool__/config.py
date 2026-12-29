"""The settings of __tool__: the table [__tool__]. It holds no logic and reads no file."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    include_hidden: bool = Field(False, description="Count files whose name starts with a dot.")
