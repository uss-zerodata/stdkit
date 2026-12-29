# Review guide

How to review a project, a change or a pull request against the standard. This
guide holds no rules.

## Steps

A review changes nothing in the project. A rule that is not met and not listed is a
finding: the user then decides whether to fix it or list it.

1. Read the `Standard` section of the `AGENTS.md` of the project. A listed rule is
   no finding, unless the list is wrong. Read the rule files of the areas you review.
   For a whole project these are all of them, with `toolchain.md`, `library.md` and
   `code.md`.
2. Run the checker from the folder of this skill:

   ```bash
   uv run --no-project --python 3.13 scripts/check_project.py PROJECT
   ```

   It reports `fault` and `listed`, with the level and the rule, and how many rules it
   checked. A clean result does not mean that the project conforms. A check by a field
   name or a word is a guess: read the code before you report it.
3. Make a safe copy, because a run must not change the project, the config of the user
   or real data:

   ```bash
   copy=$(mktemp -d); cp -r PROJECT "$copy"; cd "$copy/$(basename PROJECT)"; rm -rf .venv
   uv sync --locked --all-extras
   export XDG_CONFIG_HOME="$copy/c" XDG_STATE_HOME="$copy/s" XDG_CACHE_HOME="$copy/k"
   ```

4. In the copy run `uv run ruff check` and `uv run pytest -q`.
5. Go through the questions below, for the parts that the project has. They are a
   start, not a list of everything: read each command. For a review of one change, take
   only the areas that the change touches. With no git history, review the whole project.
6. Run the tool in the copy: `-h`, a call with no arguments, a call that fails, a pipe
   through `cat`. Many faults of `cli.md` show only in a run. Give a destroying command a
   folder of test data, and a network command a local stub server.
7. Write the report.

## Questions that need a reader

**Layers and data**

- Does a command hold logic that a second front end would repeat (`ARC-4`, `ARC-12`)?
- Is the same list, filter or count derived in two places (`ARC-12`, `UI-7`)?
- Does a function return a loose value where a result object belongs, or a command
  build its own text (`ARC-10`)? Does rendering read anything else (`ARC-10`)?
- Does each system access have one owner (`ARC-20`)? Search for `subprocess`, `open`,
  `httpx` outside the owners.
- Is the path of an external program a setting (`ARC-23`)?
- Does `import <package>.cli` load something heavy (`ARC-22`)?

**Capability**

- Does the capability work alone and mounted (`CAP-2`)? Does it build a path from its
  own name, not from the host (`CAP-41`)?
- Is the name the same everywhere (`CAP-11`)?

**Command line**

- Does stdout hold only results (`CLI-30`)? Does `--json` print one document, built
  before any display filter (`CLI-34`)?
- Is data escaped before it reaches Rich (`CLI-33`)?
- Is the message of each error one that a user can act on (`CLI-40`, `UI-32`, `UI-34`)?
- Does a destroying action ask, with `--yes`, and fail with no terminal (`CLI-50`,
  `CLI-51`)?
- Does a handler for `Exception` re-raise `typer.Exit` first (`CLI-44`)?

**Configuration**

- Is every setting that decides where data goes or who connects user-only (`CFG-21`)?
- Does the core read a file or a setting itself (`CFG-12`)?
- Is each secret a `SecretStr` (`CFG-40`)? Is it ever in a log, a message or an API
  response (`CFG-42`)?

**Interfaces**

- Does each view have its five states, and do they read differently (`UI-10` to `UI-14`)?
- Is an action that cannot run shown disabled, with the reason (`UI-3`)?
- Do the key handler, the hints and the help read one table (`UI-21`)?
- Is the wording in the form of `UI-30` to `UI-35`? Search for `successfully`,
  `please`, `!`, and `Invalid`.
- TUI: does anything block the event loop (`TUI-50`)? Do the cursor and marks follow
  identity (`TUI-42`)?
- Web: do the rules below the tokens have a literal colour (`WEB-20`)?

**API**

- Does a route hold logic (`API-5`)? Does a route take a path from the client (`API-34`)?
- Does a stream stop when the client goes (`API-24`)?
- Is the default address loopback, and is an exposure shown (`API-30` to `API-32`)?

**Model server**

- Is the failure policy stated (`LLM-20`)? Has each request a time limit and a size
  limit (`LLM-23`)?
- Is what the model returns validated before use (`LLM-24`)?

**Tests and documents**

- Does each command have a test through `invoke` (`TST-22`)?
- Is the source of `stdkit` usable in CI (`TC-42`)?

- Do the tests depend on the home folder, the network or a real program (`TST-10`)?
- Has each rule that breaks without a sign a test (`TST-21`)?
- Are the command tree and the layout in `AGENTS.md` true (`DOC-3`, `DOC-4`)?
- Is the version raised and is the level right (`REL-3`, `REL-15`)? Without tags or a
  repository this cannot be decided: state both cases.

## The report

Start with faults that break no rule: a bug is a bug. Then list MUST before SHOULD, with
the highest impact first. One defect is one finding, however many rules it breaks; the
counts count findings. For each finding give the rules, the place, what happens, and
the fix. When the order of fixes matters, say so:

```markdown
**Result:** does not conform: 2 MUST, 1 SHOULD. Checker: 1 fault. Listed: 3 rules.

- **`CLI-30`** MUST, `src/inventory/cli.py:42`: the progress text goes to stdout, so
  `inventory list | wc -l` counts it. Print it with `console.info`.
- **`CFG-21`** MUST, `src/inventory/config.py:12`: `server_url` is not user-only, so a
  project file can send data to another server. Mark it `UserOnly`.
- **`UI-32`** SHOULD, `src/inventory/render.py:9`: "Invalid value" names no object.

The table of deviations is out of date: `TC-20` is met now, so remove that row.
```

Separate what you ran from what you only read. Where the code and the deviation list
disagree, say so (`README.md`, "How a project refers to the standard"). When a rule
itself looks wrong, say that apart from the findings, as a proposal for the standard.
