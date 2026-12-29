#!/usr/bin/env python3
"""Check a project against the rules of the tool standard that can be read from its files.

    uv run --no-project --python 3.13 scripts/check_project.py PROJECT [--json]

It reads the project and changes nothing. A rule that the `Standard` table of AGENTS.md
lists is reported as `listed`, not as a fault. The last line states how many rules were
checked. A pass says nothing about the others: read references/review.md. A check by a
field name or a word is a guess, so read such a finding before you report it.

Exit code: 0 no MUST fault, 1 a MUST fault, 2 wrong use.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
FRONT_END_LIBRARIES = {"typer", "click", "rich", "textual", "fastapi", "starlette", "uvicorn"}
FRONT_END_STDKIT = ("stdkit.cli", "stdkit.console", "stdkit.tui", "stdkit.api")
FRONT_ENDS = {"cli", "render", "tui", "api", "web"}
OTHER_TEST_LIBRARIES = {"click", "argparse", "requests", "aiohttp", "toml", "tomli", "unittest"}
HEAVY_LIBRARIES = {"httpx", "fastapi", "uvicorn", "textual", "numpy", "pandas"}
SECRET_FIELD = re.compile(r"(^|_)(token|password|passwd|secret|api_key)$")
TARGET_FIELD = re.compile(r"(^|_)(url|address|server|endpoint)$")
BANNED_WORDS = re.compile(r"\b(successfully|please)\b", re.I)
AGENT_HEADINGS = [
    "What this is", "Standard", "Constraints", "Commands",
    "Layout", "Invariants", "Landmines", "Decisions",
]
ROW = re.compile(r"^\|\s*([A-Z]+-\d+)(?:\s*(?:\.\.|to)\s*([A-Z]+-\d+))?\s*\|\s*([^|]+?)\s*\|")


@dataclass(frozen=True)
class Finding:
    rule: str
    level: str  # MUST or SHOULD
    where: str
    message: str
    state: str = "fault"  # fault or listed


class Report:
    def __init__(self, listed: dict[str, str]) -> None:
        self.listed = listed
        self.findings: list[Finding] = []
        self.commands: list[str] = []

    def add(self, rule: str, where: str, message: str, level: str = "MUST") -> None:
        state = "listed" if rule in self.listed else "fault"
        self.findings.append(Finding(rule, level, where, message, state))


def section(text: str, heading: str) -> str:
    match = re.search(rf"^## {heading}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else ""


def listed_rules(agents: str) -> dict[str, str]:
    """The rules of the `Standard` section, with ranges opened against the rule files."""
    known = known_rules()
    listed: dict[str, str] = {}
    in_section = False
    for line in agents.splitlines():
        if line.startswith("## "):
            in_section = line.strip() == "## Standard"
        match = ROW.match(line) if in_section else None
        if not match:
            continue
        first, last, state = match.groups()
        if last is None:
            listed[first] = state
            continue
        prefix = first.split("-")[0]
        low, high = int(first.split("-")[1]), int(last.split("-")[1])
        for rule in known:
            head, number = rule.split("-")
            if head == prefix and low <= int(number) <= high:
                listed[rule] = state
    return listed


def known_rules() -> set[str]:
    rules: set[str] = set()
    for path in (SKILL / "references").glob("*.md"):
        rules.update(re.findall(r"^- \*\*([A-Z]+-\d+)\*\*", path.read_text(), re.M))
    return rules


def checked_rules() -> set[str]:
    source = Path(__file__).read_text()
    return set(re.findall(r'report\.add\(\s*"([A-Z]+-\d+)"', source)) & known_rules()


def standard_version() -> str:
    match = re.search(r"^Version (\d+\.\d+)", (SKILL / "README.md").read_text(), re.M)
    return match.group(1) if match else ""


def check_pyproject(root: Path, report: Report) -> dict:
    path = root / "pyproject.toml"
    if not path.exists():
        report.add("TC-2", "pyproject.toml", "the file is missing")
        return {}
    data = tomllib.loads(path.read_text())
    project = data.get("project", {})
    where = "pyproject.toml"
    backend = data.get("build-system", {}).get("build-backend")
    if backend != "uv_build":
        report.add("TC-3", where, f"the build backend is {backend}, not uv_build")
    if project.get("requires-python") != ">=3.13":
        report.add("TC-4", where, f"requires-python is {project.get('requires-python')}")
    if not re.fullmatch(r"\d+\.\d+\.\d+((a|b|rc)\d+)?", str(project.get("version", ""))):
        report.add("REL-1", where, f"the version is {project.get('version')!r}")
    requirements = list(project.get("dependencies", []))
    for extra in project.get("optional-dependencies", {}).values():
        requirements.extend(extra)
    for requirement in requirements:
        if re.search(r"==|<|~=", requirement):
            report.add("TC-20", where, f"{requirement} is not a lower bound only")
        elif ">=" not in requirement:
            report.add("TC-20", where, f"{requirement} has no lower bound")
    names = {re.split(r"[\[<>=~! ]", item)[0].lower() for item in requirements}
    if found := sorted(names & OTHER_TEST_LIBRARIES):
        report.add("TC-10", where, f"a library of the wrong kind: {', '.join(found)}")
    lint = data.get("tool", {}).get("ruff", {})
    if lint.get("line-length") != 100:
        report.add("TC-30", where, "ruff line-length is not 100")
    if set(lint.get("lint", {}).get("select", [])) != {"E", "F", "I", "UP", "B", "W", "SIM"}:
        report.add("TC-30", where, "ruff select differs from the standard")
    entries = project.get("entry-points", {})
    if "stdkit.capabilities" not in entries:
        report.add("CAP-20", where, "no entry point in the group stdkit.capabilities")
    if not (root / "uv.lock").exists():
        report.add("TC-21", "uv.lock", "the file is missing")
    source = data.get("tool", {}).get("uv", {}).get("sources", {}).get("stdkit", {})
    if isinstance(source, dict) and "path" in source and (root / ".github/workflows").exists():
        report.add("TC-42", where, "stdkit is a local path, and CI cannot resolve it")
    return data


def check_documents(root: Path, report: Report, text: str) -> None:
    for name in ("README.md", "AGENTS.md", "CLAUDE.md"):
        if not (root / name).exists():
            report.add("DOC-1", name, "the file is missing")
    claude = root / "CLAUDE.md"
    if claude.exists():
        lines = [line for line in claude.read_text().splitlines() if line.strip()]
        if len(lines) != 1 or "AGENTS.md" not in lines[0]:
            report.add("DOC-1", "CLAUDE.md", "it must be one line that points to AGENTS.md")
    readme = root / "README.md"
    if readme.exists() and "<owner>" in readme.read_text():
        report.add("REL-50", "README.md", "the install commands still hold <owner>")
    if not text:
        return
    if "State what must hold in every change" in text:
        report.add("DOC-3", "AGENTS.md", "the Constraints placeholder is still there", "SHOULD")
    headings = re.findall(r"^## (.+?)\s*$", text, re.M)
    order = [item for item in headings if item in AGENT_HEADINGS]
    if order != AGENT_HEADINGS:
        missing = [item for item in AGENT_HEADINGS if item not in headings]
        detail = f"missing: {', '.join(missing)}" if missing else "wrong order"
        report.add("DOC-2", "AGENTS.md", f"the headings do not fit: {detail}")
    match = re.search(r"tool standard (\d+\.\d+)", text)
    current = standard_version()
    if not match:
        report.add("DOC-2", "AGENTS.md", "the Standard section states no version")
    elif match.group(1) != current:
        report.add(
            "DOC-2", "AGENTS.md", f"follows {match.group(1)}; the current one is {current}",
            "SHOULD",
        )


def check_workflows(root: Path, report: Report) -> None:
    folder = root / ".github" / "workflows"
    for name in ("ci.yml", "release.yml"):
        if not (folder / name).exists():
            report.add("REL-20", f".github/workflows/{name}", "the file is missing")
    ci = folder / "ci.yml"
    if ci.exists():
        text = ci.read_text()
        where = ".github/workflows/ci.yml"
        for step in ("uv sync --locked", "uv run ruff check", "uv run pytest"):
            if step not in text:
                report.add("REL-31", where, f"the step `{step}` is missing")
        if "--frozen" in text:
            report.add("REL-32", where, "--frozen is used")
        if "workflow_call" not in text:
            report.add("REL-30", where, "release.yml cannot call it: no workflow_call")
    for path in folder.glob("*.yml") if folder.exists() else ():
        if not re.search(r"^permissions:", path.read_text(), re.M):
            report.add("REL-23", f".github/workflows/{path.name}", "no permissions block")


def layer_of(relative: Path) -> str:
    parts = relative.with_suffix("").parts
    if FRONT_ENDS & set(parts):
        return "front end"
    return "session" if parts[-1] == "session" else "core"


def imported(node: ast.AST, module: list[str]) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom):
        base = node.module or ""
        if node.level:
            base = ".".join([*module[: -node.level], base] if base else module[: -node.level])
        return [base, *(f"{base}.{alias.name}" for alias in node.names)]
    return []


def commands_of(tree: ast.AST) -> list[tuple[str, ast.FunctionDef, ast.Call]]:
    """Each Typer command of a module: its name, its function and its decorator."""
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef):
            continue
        for decorator in node.decorator_list:
            if not (isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)):
                continue
            if decorator.func.attr != "command":
                continue
            given = decorator.args[0].value if decorator.args else None
            name = given if isinstance(given, str) else node.name.replace("_", "-")
            found.append((name, node, decorator))
    return found


def annotated_aliases(tree: ast.AST) -> set[str]:
    """The names of a module that stand for an `Annotated` type (CLI-22)."""
    found = set()
    for node in getattr(tree, "body", []):
        if isinstance(node, ast.Assign) and ast.unparse(node.value).startswith("Annotated"):
            found.update(t.id for t in node.targets if isinstance(t, ast.Name))
    return found


def check_commands(tree: ast.AST, where: str, report: Report) -> list[str]:
    names = []
    aliases = annotated_aliases(tree)
    for name, node, decorator in commands_of(tree):
        names.append(name)
        spot = f"{where}:{node.lineno}"
        given = node.args.defaults
        required = len(node.args.args) - len(given)
        needs_argument = False
        for position, parameter in enumerate(node.args.args):
            annotation = ast.unparse(parameter.annotation) if parameter.annotation else ""
            if "Context" in annotation:
                continue
            if position < required:
                needs_argument = True
            if annotation in aliases:
                continue
            if not annotation.startswith("Annotated"):
                report.add("CLI-20", spot, f"{name}: {parameter.arg} is not Annotated")
            elif "help=" not in annotation:
                report.add("CLI-14", spot, f"{name}: {parameter.arg} has no help text")
        flags = {item.arg: ast.unparse(item.value) for item in decorator.keywords}
        if needs_argument and flags.get("no_args_is_help") != "True":
            report.add("CLI-12", spot, f"{name} needs arguments but has no no_args_is_help=True")
        if not ast.get_docstring(node):
            report.add("CLI-14", spot, f"{name} has no help text")
    return names


def check_handlers(tree: ast.AST, where: str, report: Report) -> None:
    """A handler for Exception in a front end must let typer.Exit through (CLI-44)."""
    for node in ast.walk(tree):
        if not isinstance(node, ast.Try):
            continue
        for position, handler in enumerate(node.handlers):
            kind = ast.unparse(handler.type) if handler.type else "Exception"
            if kind not in ("Exception", "BaseException"):
                continue
            earlier = [ast.unparse(h.type) for h in node.handlers[:position] if h.type]
            if not any("Exit" in item for item in earlier):
                report.add("CLI-44", f"{where}:{handler.lineno}", "typer.Exit is not re-raised")


def check_module(path: Path, root: Path, package: Path, report: Report) -> None:
    where = str(path.relative_to(root))
    relative = path.relative_to(package)
    tree = ast.parse(path.read_text())
    layer = layer_of(relative)
    module = [package.name, *relative.with_suffix("").parts]
    if not ast.get_docstring(tree):
        report.add("COD-10", where, "the module has no docstring")
    futures = [
        node for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module == "__future__"
        and any(alias.name == "annotations" for alias in node.names)
    ]
    if not futures:
        report.add("COD-1", where, "no `from __future__ import annotations`")
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
    }
    if layer == "front end":
        report.commands.extend(check_commands(tree, where, report))
        check_handlers(tree, where, report)
    for node in ast.walk(tree):
        spot = f"{where}:{getattr(node, 'lineno', 0)}"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "print":
                report.add("CLI-31", spot, "print is called")
            if node.func.id == "Console":
                report.add("CLI-31", spot, "a Console is created")
        if isinstance(node, ast.Assert):
            report.add("CLI-45", spot, "assert in code that runs in production")
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            text = node.value.strip()
            if id(node) not in docstrings and (BANNED_WORDS.search(text) or text.endswith("!")):
                report.add("UI-30", spot, f"wording: {text[:50]!r}")
        if isinstance(node, ast.Raise) and node.exc is not None:
            if ast.unparse(node.exc).startswith("ToolError("):
                report.add("CLI-40", spot, "a bare ToolError: raise a subclass")
        if isinstance(node, ast.Call) and ast.unparse(node.func).endswith("out.print"):
            report.add("CLI-36", spot, "out.print wraps on a pipe: use console.line", "SHOULD")
            markup = {item.arg: ast.unparse(item.value) for item in node.keywords}.get("markup")
            first = node.args[0] if node.args else None
            if markup != "False" and isinstance(first, ast.JoinedStr):
                values = [ast.unparse(v.value) for v in first.values
                          if isinstance(v, ast.FormattedValue)]
                if any("escape" not in value for value in values):
                    report.add("CLI-33", spot, "data reaches Rich markup without escape")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            target = ast.unparse(node.func)
            if target in ("typer.Exit", "sys.exit") and layer == "core":
                report.add("CLI-40", spot, f"the core calls {target}")
        if isinstance(node, ast.Raise) and layer == "core" and node.exc is not None:
            text = ast.unparse(node.exc)
            if text.startswith(("typer.Exit", "SystemExit")):
                report.add("CLI-40", spot, f"the core raises {text}")
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            if not node.name.startswith("_") and node.returns is None:
                report.add("COD-3", spot, f"{node.name} has no return annotation")
            for default in [*node.args.defaults, *node.args.kw_defaults]:
                if default is not None and ast.unparse(default).startswith(
                    ("typer.Option(", "typer.Argument(")
                ):
                    report.add("CLI-20", spot, f"{node.name} declares a default with Typer")
        for name in imported(node, module):
            own = name.split(".")[1:] if name.startswith(f"{package.name}.") else []
            top = name.split(".")[0]
            banned = top in FRONT_END_LIBRARIES or name.startswith(FRONT_END_STDKIT)
            if layer != "front end" and (banned or FRONT_ENDS & set(own)):
                report.add("ARC-2", spot, f"the {layer} imports {name}")
            elif layer == "core" and "session" in own:
                report.add("ARC-1", spot, "the core imports the session")
    for node in tree.body:
        if not (FRONT_ENDS - {"cli", "render"}) & set(relative.parts):
            for name in imported(node, module):
                if name.split(".")[0] in HEAVY_LIBRARIES:
                    report.add("ARC-22", f"{where}:{node.lineno}", f"{name} loads at import")
                    break
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = ast.unparse(node.value.func)
            if call in ("logging.basicConfig", "mkdir"):
                report.add("ARC-21", f"{where}:{node.lineno}", f"{call} runs at import")


def check_fields(config: Path, root: Path, report: Report) -> None:
    where = str(config.relative_to(root))
    for node in ast.walk(ast.parse(config.read_text())):
        if not (isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)):
            continue
        name, annotation = node.target.id, ast.unparse(node.annotation)
        spot = f"{where}:{node.lineno}"
        if SECRET_FIELD.search(name) and "SecretStr" not in annotation:
            report.add("CFG-40", spot, f"{name} looks like a secret but is no SecretStr")
        elif TARGET_FIELD.search(name) and "UserOnly" not in annotation:
            report.add("CFG-21", spot, f"{name} looks like a target but is not UserOnly")


def check_sources(root: Path, report: Report) -> None:
    source = root / "src"
    packages = [item for item in source.iterdir() if item.is_dir()] if source.exists() else []
    packages = [item for item in packages if (item / "__init__.py").exists()]
    if not packages:
        report.add("TC-2", "src", "no package under src/")
        return
    for package in packages:
        for path in sorted(package.rglob("*.py")):
            check_module(path, root, package, report)
        config = package / "config.py"
        if config.exists() and "pydantic" in config.read_text():
            text = config.read_text()
            if 'extra="forbid"' not in text and "extra='forbid'" not in text:
                report.add("CFG-10", str(config.relative_to(root)), 'no extra="forbid"')
            if "class Settings" not in text:
                report.add("CFG-10", str(config.relative_to(root)), "no model named Settings")
            check_fields(config, root, report)
        for page in (package / "web").rglob("*") if (package / "web").exists() else ():
            if page.suffix in {".html", ".css", ".js"}:
                if re.search(r"(src|href)=[\"']https?://|@import url\(", page.read_text()):
                    report.add("WEB-1", str(page.relative_to(root)), "loads from another server")


def check_tests(root: Path, report: Report) -> None:
    tests = root / "tests"
    if not tests.exists():
        report.add("TC-2", "tests", "the folder is missing")
        return
    text = "\n".join(path.read_text() for path in tests.rglob("*.py"))
    if "assert_layers" not in text and "layer" not in text.lower():
        report.add("ARC-5", "tests", "no test of the layers")
    if "lock" not in text or "--check" not in text:
        report.add("TST-24", "tests", "no test runs `uv lock --check`")
    for name in report.commands:
        if f'"{name}"' not in text:
            report.add("TST-22", "tests", f"no test invokes the command {name}")


def check_agents(root: Path, report: Report, agents: str) -> None:
    commands = section(agents, "Commands")
    for name in report.commands:
        if agents and not re.search(rf"\b{re.escape(name)}\b", commands):
            report.add("CLI-4", "AGENTS.md", f"the command {name} is not in the command tree")
    layout = section(agents, "Layout")
    for path in (root / "src").rglob("*.py") if (root / "src").exists() else ():
        if agents and path.stem != "__init__" and path.stem not in layout:
            report.add("DOC-3", "AGENTS.md", f"{path.name} is not in the layout", "SHOULD")


def run(root: Path) -> list[Finding]:
    agents_path = root / "AGENTS.md"
    agents = agents_path.read_text() if agents_path.exists() else ""
    report = Report(listed_rules(agents))
    check_pyproject(root, report)
    check_documents(root, report, agents)
    check_workflows(root, report)
    check_sources(root, report)
    check_tests(root, report)
    check_agents(root, report, agents)
    for rule in sorted(set(report.listed) - known_rules()):
        report.add("DOC-2", "AGENTS.md", f"{rule} is no rule of the standard", "SHOULD")
    return report.findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a project against the tool standard.")
    parser.add_argument("project", type=Path)
    parser.add_argument("--json", action="store_true", help="print the findings as JSON")
    args = parser.parse_args()
    if not args.project.is_dir():
        print(f"error: {args.project} is no folder.", file=sys.stderr)
        return 2
    findings = run(args.project)
    if args.json:
        print(json.dumps([asdict(item) for item in findings], indent=2))
    else:
        for item in sorted(findings, key=lambda f: (f.state, f.level, f.rule, f.where)):
            print(f"{item.state:<7}{item.level:<7}{item.rule:<8}{item.where}: {item.message}")
        faults = [item for item in findings if item.state == "fault" and item.level == "MUST"]
        should = [item for item in findings if item.state == "fault" and item.level == "SHOULD"]
        listed = [item for item in findings if item.state == "listed"]
        print(
            f"{len(faults)} MUST faults, {len(should)} SHOULD faults, {len(listed)} listed. "
            f"Checked {len(checked_rules())} of {len(known_rules())} rules: "
            "the others need a reader (references/review.md)."
        )
    return 1 if any(f.state == "fault" and f.level == "MUST" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
