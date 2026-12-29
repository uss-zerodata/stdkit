# Workflows

The steps for each kind of work, in order. This guide holds no rules: each step
points to the rule that it applies. `<skill>` is the folder of this skill.
Run a command with `uv`, never with bare `python` (`TC-1`).

Each workflow ends with [Finish a change](#finish-a-change).

## Contents

- [Start a new tool](#start-a-new-tool)
- [Add a capability to a tool](#add-a-capability-to-a-tool)
- [Add or change a command](#add-or-change-a-command)
- [Add or change a setting](#add-or-change-a-setting)
- [Add a terminal interface](#add-a-terminal-interface)
- [Add an API or an endpoint](#add-an-api-or-an-endpoint)
- [Add a browser front end](#add-a-browser-front-end)
- [Add a language model feature](#add-a-language-model-feature)
- [Call a network service](#call-a-network-service)
- [Add a dependency](#add-a-dependency)
- [Fix a fault](#fix-a-fault)
- [Bring an existing project to the standard](#bring-an-existing-project-to-the-standard)
- [Finish a change](#finish-a-change)
- [Release](#release)

## Start a new tool

1. Take the decisions of `design.md` and state the design note.
2. Create the project:

   ```bash
   uv run --no-project --python 3.13 <skill>/scripts/new_tool.py NAME \
     --description "One line" --dest PARENT_FOLDER
   ```

   With a project that has CI, name the repository of `stdkit` (`TC-42`):
   `--stdkit-git https://github.com/<owner>/<repo> --stdkit-subdir stdkit`, and
   `--owner <owner>` for the install lines. What you leave out becomes a `not met`
   row in the table of deviations: without `--stdkit-git` the project refers to the
   copy of `stdkit` in this skill, which works on this machine and not in CI. Tell
   the user. Use `--into FOLDER` when the user names the project folder itself.
3. Run `uv sync`, `uv run ruff check` and `uv run pytest -q`. They pass before you
   change anything.
4. Replace the example. It shows the pattern; it is not the tool. Find all of it with
   `grep -rniE 'scan|suffix|include_hidden|FolderError' src tests AGENTS.md README.md`.
   A tool that does not work on a folder of files has no project config (`CFG-20`):
   delete `project_config=True` and its line under "Decisions".
   Keep the file names of `ARC-30`. For each command of the tool, follow
   [Add or change a command](#add-or-change-a-command). For a tool that keeps data, see
   "State in a file" in `cookbook.md`.
   A tool with no settings: delete `config.py`, `tests/test_config.py`, the entry point
   `stdkit.settings` and its row under "Invariants". The `config` group stays
   (`CLI-60`) and says that the tool has no settings. Delete `load_settings` from `cli.py`.
5. Write the real `AGENTS.md`: what it is, constraints, command tree, layout, the
   decisions of the design note. Write the usage in `README.md`.
6. Put `<owner>` into `README.md` when you know it. Otherwise tell the user.
7. Keep `.github/workflows/`. They start to work when the project has a repository and
   a source of `stdkit` that CI can reach. Run `git init` when the user wants a
   repository. A commit needs the user to ask (`COD-30`).
8. Finish the change. The version stays `0.1.0`: it is the first.

## Add a capability to a tool

- **To a tool of one capability that stays one distribution:** the tool now holds
  several (`CAP-22`, `ARC-33`). Give each its own subpackage and its own tests, and
  a root app of its own with `root_app` and `mount_capabilities`.
- **As a distribution of its own:** start it as a new tool. It appears in any host
  whose environment holds it (`TC-41`).

Then in both cases: entry points in `pyproject.toml` (`CAP-20`), one table
(`CFG-3`), no import of the host (`CAP-50`). A use of another capability that can be
absent goes through an entry point (`CAP-54`).

## Add or change a command

1. Check the command tree in `AGENTS.md`. A new command is a decision (`CLI-4`),
   and the verb comes from `CLI-3`, the option names from `CLI-23`.
2. Write the core function and its result type first. It raises a
   `<Capability>Error` with a message of the form in `UI-32`.
3. Test the core function.
4. Add the command in `cli.py`: arguments with `Annotated` (`CLI-20`), a first
   sentence in the docstring (`CLI-14`), `no_args_is_help=True` when it needs
   arguments (`CLI-12`). It loads the settings, calls the core and calls `render`.
5. Add `--json` when a script would want the result (`CLI-34`). A command whose only
   output is success or failure has none (`CLI-35`).
6. Ask before destroying data, with `stdkit.console.confirm` (`CLI-50` to `CLI-52`,
   `UI-2`). Show that a slow action runs, with `stdkit.console.status` (`UI-4`). A verb
   that `CLI-3` does not have is fine when it says more than a verb of the table: write
   it under "Decisions".
7. Test through `stdkit.testing.invoke`, with stdout and stderr apart (`TST-22`).
8. A feature lands in every front end that the capability has (`UI-6`, `API-6`).
9. Update the command tree in `AGENTS.md` and the usage in `README.md` (`DOC-4`).

## Add or change a setting

1. Decide: does it need to be a setting at all (`design.md`, step 6)?
2. Add the field to `Settings` with a default and a `description` (`CFG-10`).
3. Where data goes or who connects: mark it `UserOnly` (`CFG-21`). A secret is a
   `SecretStr` (`CFG-40`). Text that can go to another machine says so in the
   description (`LLM-13`). Update the set in the `assert_settings` test.
4. Read it in the front end and pass the value to the core (`CFG-12`).
5. The order of layers is done by `load_settings`. An option on the command line
   wins over it (`CLI-24`): pass the option when it is given.
6. Removing or renaming a key breaks users (`REL-3`).

## Add a terminal interface

1. Choose the pattern, and record it under "Decisions" (`design.md`, step 7).
2. Add the extra: `tui = ["stdkit[tui]>=0.1"]` (`TC-12`).
3. Add `[<capability>.keys]` as a nested model of `Settings` (`CFG-50`).
4. Write `tui/` from the terminal interface example in `cookbook.md`: a subclass of
   `BaseApp`, a `RowList`, work in a thread.
5. Add a command that imports `tui/` inside the function (`TUI-1`).
6. Build each state of `UI-10` to `UI-14`, and test with `app.run_test()` (`TUI-59`).
   Tests with `async def` need `pytest-asyncio` in the dev group, and
   `asyncio_mode = "auto"`.

## Add an API or an endpoint

1. Add the extra: `api = ["stdkit[api]>=0.1"]`.
2. Write `api/__init__.py` with `router`, and `api/schemas.py` (`API-2`, `API-4`).
3. Register the router in the group `stdkit.routers` (`CAP-20`).
4. Add `serve` with `--host` and `--port`, and import `api` inside the function
   (`API-1`). The default address is loopback (`API-30`).
5. A route calls the function that the other front ends call (`API-5`). Choose the
   stream type from `API-20` to `API-22`.
6. Test with `TestClient` (`TST-23`).

For an API that listens beyond loopback, go through `API-31` to `API-36` one by one.

## Add a browser front end

1. Record the kind of front end under "Decisions" (`design.md`, step 7).
2. Put templates and static files in `web/` (`WEB-2`). Nothing loads from another
   server (`WEB-1`).
3. Write the tokens of `WEB-22`, both themes, and the tests of `WEB-20` and `WEB-23`.
4. Run the keys through one table (`WEB-10`, `UI-21`).
5. Keep the state that a user would share in the URL (`WEB-11`).

## Add a language model feature

1. Choose the failure policy, and state it in the module docstring (`LLM-20`).
2. Add the extra `stdkit[models]` (`LIB-7`), and register
   `model_server = "stdkit.models:ModelServerSettings"` in `stdkit.settings`.
3. Take a `ModelServer` as an argument of the core (`LLM-3`). The front end builds
   it with `connect`. `None` means not available (`LLM-14`).
4. Keep the prompt in one constant or file (`LLM-30`).
5. Validate what the model returns (`LLM-24`).
6. Test with `FakeModelServer` (`LLM-4`).

## Call a network service

1. Write one owner module from "An HTTP client" in `cookbook.md` (`ARC-20`).
2. The address is user-only and the key is a `SecretStr` (`CFG-21`, `CFG-40`). The
   description of the setting says what is sent there (`LLM-13`).
3. Give it a time limit, and do not follow a redirect with a key (`ARC-24`).
4. Run `uv add httpx`. Import it inside the function (`ARC-22`).
5. Test with `httpx.MockTransport`, and run it once against a real local server.

An address in the data of the tool, not in a setting, is no target of `CFG-21`: steps 2
and 3 apply only as far as a key exists. For many addresses, fetch them at the same time
with `httpx.AsyncClient`, a bounded `asyncio.Semaphore` and `asyncio.timeout`: the
timeout of `httpx` limits one read, so a slow server can pass it.

## Add a dependency

Check `TC-10` and the standard library first (`TC-11`). Then `uv add <pkg>`. This
writes a lower bound (`TC-20`) and updates `uv.lock`. State the reason in one
sentence to the user. A raised lower bound of a runtime dependency is a patch.

## Fix a fault

1. Write a test that fails for the reason of the fault.
2. Fix the fault at its cause, not in the front end that showed it.
3. When the fault can come back without a sign, add a row under "Invariants" in
   `AGENTS.md`. When it came from a trap in another program, add it under
   "Landmines", with the version (`COD-12`).
4. A trap that any tool can meet is a proposal for `landmines.md`.

## Bring an existing project to the standard

Migrate step by step. Each step leaves the tests passing.

1. Run `check_project.py`, and read `review.md`.
2. Write the `Standard` section of `AGENTS.md`, with every rule that is not met as
   `not met`. The project now states the truth, and it is the plan.
3. Add the tests of `ARC-5` and `TST-24` first: they guard the rest of the work.
4. Then in this order: `pyproject.toml`, the file layout, errors and exit codes,
   output through the consoles, settings, entry points, documents, workflows.
5. Replace a local stand-in for `stdkit` with `stdkit`. Remove `LIB-1` and the rows
   that depended on it from the table.
6. Remove each row of the table when its rule is met.

Do this only when the user asks. Otherwise a deviation is migrated when you change
that code for another reason.

## Finish a change

1. `uv run ruff format`, then `uv run ruff check` is clean and `uv run pytest -q`
   passes (`TST-30`).
2. Run the affected entry point once by hand (`TST-31`). A test does not show what
   a user sees.
3. Run `check_project.py` on the project. Fix each fault that your change caused.
4. Decide the version (`REL-10`):

   ```bash
   git tag --list "v$(uv version --short)"   # empty: this version is pending
   uv version --bump patch                   # or minor
   ```

   | The change                                         | Action                                          |
   | -------------------------------------------------- | ----------------------------------------------- |
   | Only documents, tests, CI, dev dependencies, refactor | Nothing (`REL-13`)                           |
   | Same or lower level than the pending version needs | Nothing (`REL-15`)                              |
   | Corrects behaviour                                 | Raise patch                                     |
   | Adds something, and all else still works           | Raise minor                                     |
   | Breaks a user or a host, major is `0`              | Raise minor (`REL-4`)                           |
   | Breaks a user or a host, major is 1 or more        | Stop. Name what breaks and ask (`REL-12`)       |

   Compare with the last released version. A pending `1.4.3` with a new command
   becomes `1.5.0`. A project with no repository has no tags: it is on its first
   version, which stays until the first release.
5. Keep the table of deviations true. Update `AGENTS.md` and `README.md`.
6. Report to the user: what changed, the version level and the reason in one
   sentence, the results of the checks, and what you ran by hand.
7. Do not commit or push unless the user asks (`COD-30`). A commit subject has the
   form of `REL-16`.

## Release

A release is a push to `main` with a version that has no tag (`REL-40`). There is no
other step. To check first:

```bash
uv version --short
git tag --list "v$(uv version --short)"   # empty: this push releases
uv build                                  # the same build as the workflow
```

The push happens only when the user asks.
