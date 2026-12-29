from __future__ import annotations

from stdkit.testing import assert_settings

from __tool__.config import Settings


def test_settings():
    assert_settings(Settings, user_only=set())
