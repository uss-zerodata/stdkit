from __future__ import annotations

import subprocess
from pathlib import Path

from stdkit.testing import assert_layers


def test_layers():
    assert_layers("__tool__")


def test_lock_is_current():
    # The one test that runs a real program (TST-10): --offline keeps it off the network.
    root = Path(__file__).parents[1]
    subprocess.run(["uv", "lock", "--check", "--offline"], cwd=root, check=True)
