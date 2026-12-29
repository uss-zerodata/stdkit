#!/usr/bin/env python3
"""Create a new tool from assets/template. Uses the standard library only.

    uv run --no-project --python 3.13 scripts/new_tool.py NAME --description "..." --dest DIR

The default source of stdkit is its repository, at the tag of the stdkit version in this
checkout (TC-42). --stdkit-local uses the copy in this checkout instead: for work on stdkit
itself, not for CI.
What the choices leave open is written into the table of deviations of AGENTS.md.
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
TEMPLATE = SKILL / "assets" / "template"
NAME = re.compile(r"[a-z][a-z0-9_]*")
MAX_DESCRIPTION = 88  # it must fit one line of texts.py (TC-30)
STDKIT_GIT = "https://github.com/uss-zerodata/stdkit"
STDKIT_SUBDIR = "stdkit"


def standard_version() -> str:
    """The version of the standard, from the first `Version` line of README.md."""
    for line in (SKILL / "README.md").read_text().splitlines():
        if line.startswith("Version "):
            return line.split()[1].rsplit(".", 1)[0]  # 1.2.6 -> 1.2, as DOC-2 writes it
    return "?"


def stdkit_version() -> str:
    with (SKILL / "stdkit" / "pyproject.toml").open("rb") as stream:
        return tomllib.load(stream)["project"]["version"]


def stdkit_source(args: argparse.Namespace) -> str:
    if args.stdkit_local:
        # Not editable: an editable install would write __pycache__ into this skill.
        return f'stdkit = {{ path = "{SKILL / "stdkit"}" }}'
    subdir = f', subdirectory = "{args.stdkit_subdir}"' if args.stdkit_subdir else ""
    tag = f', tag = "v{stdkit_version()}"' if args.stdkit_git == STDKIT_GIT else ""
    return f'stdkit = {{ git = "{args.stdkit_git}"{subdir}{tag} }}'


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a new tool from the template.")
    parser.add_argument("name", help="lower case, words joined with _ (CAP-11)")
    parser.add_argument("--description", required=True, help="one line: what the tool does")
    place = parser.add_mutually_exclusive_group()
    place.add_argument("--dest", type=Path, default=Path.cwd(), help="the parent folder")
    place.add_argument("--into", type=Path, help="the project folder itself; it can be empty")
    parser.add_argument("--owner", help="the GitHub owner, for the install lines in README.md")
    parser.add_argument(
        "--stdkit-git", default=STDKIT_GIT, help="git URL of the repository that holds stdkit"
    )
    parser.add_argument(
        "--stdkit-subdir", default=STDKIT_SUBDIR, help="the folder of stdkit in that repository"
    )
    parser.add_argument(
        "--stdkit-local", action="store_true", help="use the stdkit of this checkout (not for CI)"
    )
    args = parser.parse_args()

    if not NAME.fullmatch(args.name):
        print(f"error: {args.name} is no valid name: use a-z, 0-9 and _.", file=sys.stderr)
        return 2
    if len(args.description) > MAX_DESCRIPTION or '"' in args.description:
        limit = f"at most {MAX_DESCRIPTION} characters and no double quote"
        print(f"error: the description needs {limit}.", file=sys.stderr)
        return 2
    target = args.into or args.dest / args.name
    if target.exists() and any(target.iterdir()):
        print(f"error: {target} exists and is not empty.", file=sys.stderr)
        return 1

    camel = "".join(part.capitalize() for part in args.name.split("_"))
    words = {
        "__Tool__": camel,
        "__tool__": args.name,
        "__description__": args.description,
        "__owner__": args.owner or "<owner>",
        "__standard__": standard_version(),
    }
    for source in sorted(TEMPLATE.rglob("*")):
        relative = str(source.relative_to(TEMPLATE)).replace("__tool__", args.name)
        destination = target / relative
        if source.is_dir():
            destination.mkdir(parents=True, exist_ok=True)
            continue
        text = source.read_text()
        for word, value in words.items():
            text = text.replace(word, value)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text)
    with (target / "pyproject.toml").open("a") as stream:
        stream.write(f"\n[tool.uv.sources]\n{stdkit_source(args)}\n")

    debts = []
    if args.stdkit_local:
        debts.append("| TC-42 | not met | `stdkit` is a local path. CI cannot resolve it. |")
        print("warning: stdkit is a local path. CI needs its repository.", file=sys.stderr)
    if not args.owner:
        debts.append("| REL-50 | not met | `README.md` has no owner yet. |")
    if debts:
        agents = target / "AGENTS.md"
        header = "| ---- | ----- | ------ |\n"
        agents.write_text(agents.read_text().replace(header, header + "\n".join(debts) + "\n"))
    print(
        f"{target} created. Next:\n  cd {target}\n  uv sync\n"
        "  uv run ruff check\n  uv run pytest -q"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
