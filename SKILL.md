---
name: python-standard
description: The owner's personal standard for Python tools, built with uv, Typer, Rich, Textual, FastAPI and pydantic, with the shared library stdkit, a project template and a conformance checker. It covers how to design, build, test, review and release a tool: architecture, capabilities that mount into other tools, CLI, configuration, terminal and browser interfaces, HTTP API, language model clients, version numbers and GitHub CI. Use it before you create, scaffold, plan, extend, restructure, split, merge, debug, review, audit or release any Python CLI, TUI, API or browser front end project, before you add a command, a setting, a key binding or an endpoint to one, and before you write or revise its AGENTS.md. Use it also when the user says "my standard", "my python tools", "my defaults", or asks for a new Python tool or script that should become one, even when they do not name the standard.
---

# Python tool standard

This folder is the standard, with the code that implements it. This file is the entry
point for an agent: it says what to read and how to work. It holds no rules of its
own, so that each rule exists once. All paths are relative to this folder.

## What to read

Read only what the task needs. Most requests touch several rows of the table: read the
files of each row once.

1. For a change of code, read `references/architecture.md` and
   `references/capability.md` first. `README.md` gives the meaning of MUST and SHOULD,
   and the form of the deviation table.
2. Read the files for the task, in `references/`:

| Task | Workflow in `workflows.md` | Rule files |
|---|---|---|
| Decide what to build | none: read `design.md` | `architecture.md`, `capability.md` |
| Start a new tool | Start a new tool, then Add or change a command for each command | `design.md`, `toolchain.md`, `cli.md`, `interface.md`, `configuration.md`, `documents.md`, `testing.md`, `library.md`; `release.md` when you touch a workflow |
| Add or change a command or an option | Add or change a command | `cli.md`, `interface.md`; `design.md` for a new command |
| Add or change a setting, a config file, a secret | Add or change a setting | `configuration.md` |
| Work on a terminal interface | Add a terminal interface | `interface.md`, `tui.md`, `cookbook.md` |
| Work on an endpoint, a stream, a server | Add an API or an endpoint | `api.md`, `cookbook.md` |
| Work on pages in a browser | Add a browser front end | `interface.md`, `web.md`, `api.md` |
| Use a language model | Add a language model feature | `models.md`, `configuration.md`, `cookbook.md` |
| Write a message, a label, a key hint | none | `interface.md` |
| Add a dependency, change `pyproject.toml` | Add a dependency | `toolchain.md` |
| Run an external program | none: read "An owner module" in `cookbook.md` | `architecture.md`, `testing.md` |
| Call a network service | Call a network service | `configuration.md`, "An HTTP client" in `cookbook.md` |
| Keep data in a file | none: read "State in a file" in `cookbook.md` | `architecture.md`, `configuration.md` |
| Fix a fault | Fix a fault | `testing.md` |
| Write tests | none | `testing.md` |
| Write or revise `AGENTS.md` or `README.md` | none | `documents.md`, and `README.md` of this folder |
| Review a project or a change | none: read `review.md` | all rule files for a project; for a change, what it touches |
| Bring a project to the standard | Bring an existing project to the standard | `review.md` |
| Finish a change, raise a version | Finish a change | `testing.md`, `release.md` |
| Touch a workflow, release | Release | `release.md` |
| Use or change the shared library | none | `library.md` |

`code.md` applies to all code that you write. `cookbook.md` is long: go to the section by its
contents. Read `landmines.md` before you debug a fault in Typer, Rich, Textual or uv.

3. Read the `AGENTS.md` of the project. Its "Standard" section lists the rules that
   the project does not meet, and the decisions that the standard leaves to it.

## What you have

- **`scripts/new_tool.py`** creates a complete tool that passes its tests. Use it for
  each new tool; do not write the files by hand.
- **`scripts/check_project.py`** checks a project and changes nothing. Use it in a
  review, and at the end of a change. It reads a part of the rules, and it says how many:
  a clean result does not mean that the project conforms.
- **`scripts/verify_skill.py`** proves the skill after a change of `stdkit`, the template
  or the cookbook.

Run each with `uv run --no-project --python 3.13 scripts/<name>.py`.
- **`stdkit/`** is the shared library of `library.md`, with its tests. Use it. Do not
  write a console, a config loader, a question, an atomic write, a command boundary or a
  model client in a project.

## How to work

- **Be proportionate.** A question about the standard gets an answer with the rule, not
  a project. A one-off script that the user will throw away does not need the
  standard. A request for a tool, also a small one, gets the whole standard.
- **The standard is the target, not a description of the project.** Existing code can
  differ from it. Write new code to the standard. Do not copy a deviation into new code.
  Do not migrate a deviation unasked; migrate it when you change that code for another
  reason.
- **Keep the list of deviations true.** When you find a rule that the project does not
  meet and its `AGENTS.md` does not list, tell the user and add it. A review reports it
  and changes nothing. When your change makes the project meet a listed rule, remove it
  from the list.
- **Design in capabilities.** New functionality has a pure core and a Typer `app`, and is
  registered through an entry point. State the design before the code (`design.md`).
- **Write in this order:** result types, core, core tests, front end, front end tests.
  A front end that exists before its core collects logic.
- **Finish a change completely.** Before you report it as done, do the steps of "Finish a
  change" in `workflows.md`: lint, tests, one run by hand, the checker, and the version.
  Raise a patch or a minor version yourself with `uv version --bump`, and tell the user
  the level and the reason. Ask before a major version.
- **Cite the rule.** When you explain a decision, or state why you did not do something,
  name the identifier (`CFG-21`).
- **Do not ask what the standard answers.** The stack, the layout and the interface rules
  are decided. Ask the user only about what the standard leaves to the project and its
  `AGENTS.md` does not answer. `design.md` lists the cases.
- **Do not commit or push unless the user asks** (`COD-30`).

## Changes of the standard

- If the work shows that a rule is wrong or missing, tell the user and propose the change.
  Do not work around the rule silently, and do not change this folder unasked.
- The standard names no project. Do not add a reference to a project, or a rule for one
  project, to this folder. Such a decision belongs in the `AGENTS.md` of that project.
- A change of a rule follows `README.md`: a new identifier for a new rule, no identifier
  used twice, the version raised, and a line in the table of changes.
- A change of the template, the cookbook or `stdkit` passes `scripts/verify_skill.py`
  before it is done. Keep `library.md` and the code of `stdkit/` equal.
- A file `STANDARDS.md` outside this folder is an older version in one file. It is not in
  use. Do not apply it.
