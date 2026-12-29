# Tool standard

Version 1.2.7

This folder is the common specification for Python command line tools: their
architecture, the interfaces between them, the way they are built and the
behaviour of their user interfaces. Every tool follows the same one. A person
or an agent who knows one tool then knows where things are in all of them, and
a piece of functionality can be used from more than one tool.

The standard describes the target. It does not describe any project. A project
refers to the standard; the standard does not refer to a project.

## Files

The rules are in `references/`. Read `architecture.md` and `capability.md`
before any work on a tool. Read the others when the task touches their subject.

The folder is also an agent skill. `SKILL.md` is the entry point for a coding
agent: it says which files to read for which task, and how to work with the
standard. It holds no rules. To install the skill, link this folder into the
skills folder of the agent under the name `stdkit`, or clone the repository there:
the repository is this folder.

| Folder or file            | Content                                                                 |
| ------------------------- | ----------------------------------------------------------------------- |
| `references/`             | The rule files below, and the guides `design.md`, `workflows.md`, `review.md`, `cookbook.md`, `landmines.md`. The guides hold no rules. |
| `stdkit/`                 | The shared library that `library.md` specifies, as a distribution with its tests. |
| `assets/template/`        | The project that `scripts/new_tool.py` copies.                          |
| `scripts/new_tool.py`     | Creates a new tool from the template.                                   |
| `scripts/check_project.py` | Checks a project against the rules that can be read from its files.    |
| `scripts/verify_skill.py` | Proves the skill: a new tool plus all of `cookbook.md` passes.          |

| File               | Prefix | Subject                                                       |
| ------------------ | ------ | ------------------------------------------------------------- |
| `toolchain.md`     | `TC`   | Tools, libraries, `pyproject.toml`, versions                  |
| `architecture.md`  | `ARC`  | Layers, package layout, rules for imports                     |
| `capability.md`    | `CAP`  | The unit of functionality, its contract, how a host mounts it |
| `cli.md`           | `CLI`  | Commands, options, output streams, errors, exit codes         |
| `configuration.md` | `CFG`  | Config files, settings models, secrets                        |
| `interface.md`     | `UI`   | Behaviour and wording that all front ends share               |
| `tui.md`           | `TUI`  | Terminal interfaces                                           |
| `api.md`           | `API`  | HTTP APIs, streams, network exposure                          |
| `web.md`           | `WEB`  | Browser front ends                                            |
| `models.md`        | `LLM`  | Clients of a language model server                            |
| `testing.md`       | `TST`  | Tests                                                         |
| `code.md`          | `COD`  | Code conventions and logging                                  |
| `documents.md`     | `DOC`  | Project documents                                             |
| `release.md`       | `REL`  | Version numbers of a tool, GitHub CI, releases                |
| `library.md`       | `LIB`  | The shared library that implements the common parts           |

## Wording

- **MUST** is a rule. A tool that does not follow it does not conform, and
  says so (see below).
- **SHOULD** is the default. A project can decide otherwise when it has a
  reason, and writes the reason down.
- There is no "may". What the standard does not state is the decision of the
  project.

Each rule has an identifier (`CFG-4`). An identifier is never used again for
another rule. A rule that is removed keeps its identifier and is marked
"withdrawn".

## How a project refers to the standard

The `AGENTS.md` of a project states the version of the standard that it
follows, and lists each rule that it does not meet, with the reason:

```markdown
## Standard

Follows the tool standard 1.2.

| Rule   | State             | Reason                                                               |
| ------ | ----------------- | -------------------------------------------------------------------- |
| CFG-2  | not met           | Settings are still dataclasses. Migrate with the next config change. |
| CLI-35 | decided otherwise | `export` prints the path it wrote, because scripts read it.          |
```

The state has one of two values:

- **not met** is a debt. The project intends to meet the rule.
- **decided otherwise** is permanent. The project does not intend to meet the
  rule, and the reason says why. For a MUST rule this states that the project
  does not conform at that point, and that this is deliberate.

A rule that cannot apply is not listed. A tool without a browser front end does
not list the `WEB` rules. A rule that is not in the list is met or does not
apply. A range of rules is written `REL-20..REL-50`. Where the list and the
code disagree, the list is wrong and is corrected in the same change.

## Versions of the standard

- The third number changes for a correction of wording.
- The second number changes for a new SHOULD rule, or a new MUST rule that a
  conforming tool already meets.
- The first number changes when a tool that conformed does not conform any
  more.

When a rule turns out to be wrong, change the standard. Do not work around the
rule in a project.

## Names and home

The library is `stdkit`, and the skill that holds this standard is the
`stdkit` skill. Both live in one repository, https://github.com/uss-zerodata/stdkit:
the standard at its root, the library in `stdkit/`. A tag `v<version>` marks each
release of the library (`REL-15`); a tool names it in `[tool.uv.sources]` (`TC-42`).
The entry point groups take their names from the library (`stdkit.capabilities`,
`stdkit.routers`, `stdkit.settings`).

## Changes

| Version | Date       | Change                                                                                                                                                               |
| ------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.0.0   | 2026-10-13 | First version.                                                                                                                                                       |
| 1.1.0   | 2026-10-13 | New `release.md`: rules for version numbers and the two GitHub workflows. The CI and release rules moved there from `documents.md` (`DOC-10` to `DOC-22` withdrawn). |
| 1.2.0   | 2026-11-01 | Rule files moved to `references/`. `stdkit` exists (0.1.0), and its interfaces in `library.md` follow the code. New: `ARC-24`, `CAP-35`, `CAP-36`, `CLI-36`, `CLI-52`, `TC-6`, `TC-42`, `LIB-7`. Changed: `ARC-1` (the start of a front end), `ARC-20` (owner modules are in the core), `ARC-30` (`texts.py`, owner modules), `CLI-3` (`delete`), `CLI-23` (`--force`), `CLI-32` (no fixed width), `CLI-51` (exit code 2), `UI-3` (on the command line), `UI-31` (remove and delete), `UI-33` (lines with no kind), `TST-10` and `TST-24` (they contradicted each other), `TST-12` (seams of a command), `REL-22` (a maker without major tags). Rules that read as permissions are worded as prohibitions. The states of the deviation table are defined. New guides, a project template and two scripts. |
| 1.2.1   | 2026-12-11 | `stdkit` 0.2.0: `stdkit.api.serve` takes `access_log`, so a server can keep the addresses of its clients out of the log. No rule changed. |
| 1.2.2   | 2026-12-11 | `stdkit` 0.2.1: `config show` hides secrets in nested tables too, a config file that holds such a secret is written with mode 600 (`CFG-42`), and a request header with a byte outside UTF-8 no longer stops the origin check with an error. No rule changed. |
| 1.2.3   | 2026-12-29 | `stdkit` 0.2.2: `stdkit.testing` gives each test consoles without colour (`plain_consoles`). Started on a terminal, captured output held escape codes. New landmine. No rule changed. |
| 1.2.4   | 2026-12-29 | `stdkit` 0.3.0: `stdkit.console.ask_hidden` (a value the screen does not show) and `choose` (one item of a numbered list), both with the behaviour of `confirm` on a pipe (`CLI-51`). No rule changed; `CLI-51` names them. |
| 1.2.5   | 2026-12-29 | The standard and `stdkit` have their own repository; the skill is named `stdkit`. `scripts/new_tool.py` refers to `stdkit` by git and tag by default (`--stdkit-local` for the copy), and the template asks for `stdkit>=0.3`. No rule changed. |
| 1.2.6   | 2026-12-29 | `stdkit` 0.4.0: `stdkit.console.stdin_is_terminal()`, the public check that a command which asks on its own uses (`invoke(terminal=True)` drives it). The template names the version of the standard it was made with. No rule changed. |
| 1.2.7   | 2026-12-29 | `stdkit` 0.4.1: `console.line` writes its text exactly (Rich expanded tabs and dropped a carriage return), and neither console turns `:name:` into an emoji. No rule changed. |
