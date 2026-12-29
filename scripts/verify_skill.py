#!/usr/bin/env python3
"""Prove that the skill works: new_tool.py, then every block of cookbook.md, then all checks.

    uv run --no-project --python 3.13 scripts/verify_skill.py [--keep]

It works in a temporary folder and changes nothing in the skill.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
BLOCK = re.compile(r"```python\n# (file|append|prepend): (\S+)\n(.*?)```", re.S)
EXTRAS = ["stdkit[tui,api,models]"]
DEV = ["pytest-asyncio", "httpx"]
COOK = ["CLI-4", "DOC-3", "TST-22"]
NAMES = ["alpha", "notes", "zebra_tool"]


def run(step: str, command: list[str], cwd: Path) -> None:
    print(f"== {step}", flush=True)
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    if done.returncode != 0:
        print(done.stdout[-4000:], done.stderr[-4000:], sep="\n")
        sys.exit(f"failed: {step}")
    lines = done.stdout.strip().splitlines()
    if lines:
        print(lines[-1])


def apply_cookbook(project: Path) -> int:
    blocks = BLOCK.findall((SKILL / "references" / "cookbook.md").read_text())
    for kind, name, body in blocks:
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if kind == "file":
            path.write_text(body)
        elif kind == "prepend":
            text = path.read_text()
            marker = "from .scan import scan_folder\n"
            path.write_text(text.replace(marker, marker + body, 1))
        else:
            with path.open("a") as stream:
                stream.write("\n\n" + body)
    return len(blocks)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true", help="keep the temporary folder")
    args = parser.parse_args()
    folder = Path(tempfile.mkdtemp(prefix="verify-skill-"))
    project = folder / "inventory"
    python = "--python", "3.13"
    run("stdkit tests", ["uv", "run", *python, "--all-extras", "pytest", "-q"], SKILL / "stdkit")
    run("stdkit lint", ["uv", "run", *python, "--all-extras", "ruff", "check"], SKILL / "stdkit")
    script = SKILL / "scripts" / "new_tool.py"
    check = SKILL / "scripts" / "check_project.py"
    run(
        "new tool",
        [sys.executable, str(script), "inventory", "--description", "A test", "--dest", str(folder),
         "--stdkit-local"],
        SKILL,
    )
    run("template lint", ["uv", "run", "ruff", "check"], project)
    run("template format", ["uv", "run", "ruff", "format", "--check"], project)
    run("template tests", ["uv", "run", "pytest", "-q"], project)
    run("template conformance", [sys.executable, str(check), "."], project)
    for name in NAMES:  # the order of imports depends on the name
        run(
            f"new tool {name}",
            [sys.executable, str(script), name, "--description", "A test", "--dest", str(folder),
             "--stdkit-local"],
            SKILL,
        )
        run(f"lint {name}", ["uv", "run", "ruff", "check"], folder / name)
    print(f"== cookbook: {apply_cookbook(project)} blocks")
    pyproject = project / "pyproject.toml"
    text = pyproject.read_text().replace('"stdkit>=0.3"', '"stdkit[tui,api,models]>=0.3"')
    text = text.replace('testpaths = ["tests"]', 'testpaths = ["tests"]\nasyncio_mode = "auto"')
    text = text.replace(
        "[project.entry-points.\"stdkit.settings\"]",
        '[project.entry-points."stdkit.routers"]\ninventory = "inventory.api:router"\n\n'
        '[project.entry-points."stdkit.settings"]',
    )
    pyproject.write_text(text)
    # The cookbook shows code, not a finished project, so these rows are true here.
    agents = project / "AGENTS.md"
    header = "| ---- | ----- | ------ |\n"
    rows = "".join(f"| {rule} | not met | The cookbook is a set of examples. |\n" for rule in COOK)
    agents.write_text(agents.read_text().replace(header, header + rows))
    run("add dev dependencies", ["uv", "add", "--dev", *DEV], project)
    # The prepended imports land in one place; an author sorts them with this command.
    run("sort imports", ["uv", "run", "ruff", "check", "--select", "I", "--fix"], project)
    run("cookbook lint", ["uv", "run", "ruff", "check"], project)
    run("cookbook tests", ["uv", "run", "pytest", "-q"], project)
    run("commands", ["uv", "run", "inventory", "-h"], project)
    run("cookbook conformance", [sys.executable, str(check), "."], project)
    if args.keep:
        print(f"kept: {folder}")
    else:
        shutil.rmtree(folder)
    print("All steps passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
