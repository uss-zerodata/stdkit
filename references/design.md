# Design guide

How to go from an idea to a design that fits the standard. This guide holds no
rules. It gives the order of the decisions and the way to take each one.

The stack, the layout and the interface rules are decided. A design only answers
the questions below. Most have a clear answer from the request. Take that answer,
state it, and go on. Ask the user only where a wrong guess costs real rework.

## The order of the decisions

### 1. What is the capability?

Write one sentence: "`<name>` <verb>s <thing> so that <user> can <result>."
If the sentence needs "and" for two unrelated results, there are two capabilities.

| The new functionality                                           | Result                                 |
| --------------------------------------------------------------- | -------------------------------------- |
| Extends what an existing capability does, on the same data      | A command or module in that capability |
| Is useful without the existing tool, or to a second tool        | A new capability                       |
| Is needed by a second capability, and holds no logic of a capability | Move it to `stdkit` or a package of its own (`LIB-3`, `CAP-53`) |
| Is one job with its own users and its own install               | A new tool: a distribution with one capability |

A capability is a design unit, not a distribution. Start with one capability in
one tool (`CAP-21`). Split later: the entry point mechanism makes this cheap.

Choose the name once: it is the package, the command, the config table and the
API prefix (`CAP-11`). It is short and it names the thing, not the technique.

### 2. What are the results?

Before any command, write the result types in `models.py`. A frozen dataclass per
result, a `StrEnum` per fixed vocabulary. If the results are clear, the core is a
set of functions that produce them, and each front end only shows them.

Then write the function signatures of the core. Each takes its input as arguments
and returns a result object or raises a `<Capability>Error`.

### 3. What touches the system?

List each set of files, external program and network service. Each gets one owner
module (`ARC-20`) and a seam for tests (`TST-12`). An external program also gets a
setting for its path (`ARC-23`). Files of the tool go to the paths of the host
(`CFG-2`), with no setting. Decide this now: it is what makes the rest testable.

For a tool that keeps data, choose the format and the identity of a record here. A JSON
or TOML file is enough until a query needs more; then `sqlite3`. See "State in a file"
in `cookbook.md`.

### 4. Which front ends?

Start with the command line. Add another only when the work needs it.

| The user                                                             | Front end                              |
| -------------------------------------------------------------------- | -------------------------------------- |
| Gives a command and reads a result, or a script does                 | Command line only                      |
| Explores a list, or reviews and decides item by item                 | Add a TUI (`tui.md`)                   |
| Another program or front end needs the data over HTTP                | Add an API (`api.md`)                  |
| Needs layout that a terminal cannot give, or works from another device | Add a browser front end (`web.md`)   |

The command line stays when another front end is added. Scripts and tests use it.
Each added front end is an optional extra, unless it is the purpose of the tool
(`TC-12`).

### 5. Is there a session?

A session exists when more than one front end shows the same live state (`ARC-3`):
a TUI and an API on the same running jobs. A command that runs and stops has none.
Do not add one in advance.

### 6. Which settings?

For each value ask: does it differ between users, or between projects? If neither,
it is a constant (`COD-5`). Ask for each setting: does it decide where data goes or
who connects? Then it is user-only (`CFG-21`). Add a project config only for a tool
that works on a folder of files (`CFG-20`).

### 7. The decisions for each front end

Take these only for a front end that the tool has. Record each under "Decisions" in
`AGENTS.md`.

| Decision                     | How to take it                                                                                       |
| ---------------------------- | ---------------------------------------------------------------------------------------------------- |
| TUI pattern                  | The main action is to find one item in a long list: filter pattern. It is to work on items: action pattern. |
| Browser front end            | Pages that read and filter: rendered on the server, no build step. A rich interaction that the server cannot give: an application with a build step, committed output (`WEB-3`). |
| Network exposure             | Loopback only, unless the request names another device. Then: the user-only setting or the option of `API-31`, and the password decision of `API-36`. |
| Failure policy of a model feature | Nobody asked for the result: background aid. The user waits for it: reports failures (`LLM-20`). |

## When to ask the user

Ask before code in these cases, and only these:

- What the tool is for is unclear, or two readings give different tools.
- The command tree of a new tool has a real alternative: a different set of commands,
  not a different spelling of an argument. It is stable once released (`CLI-4`), so
  show it before it is built.
- The change breaks something: a major version (`REL-12`).
- Data leaves the machine, or a server listens beyond loopback, and the request does
  not say so.
- A new runtime dependency outside `TC-10` looks needed.

## The design note

For a new tool, a new capability or a change of the command tree, state the design
to the user before you write code. Keep it short:

```markdown
**<name>**: <the one sentence>

Commands: `<name> list`, `<name> scan FOLDER [--json]`
Results: `ScanResult(folder, counts)`, `SuffixCount(suffix, files)`
Owners: `store.py` owns the database file; `git.py` owns the git program
Settings: `[<name>] exclude` (project config), no user-only settings
Front ends: command line. No TUI: nothing to explore.
Open question: <only what the user has to decide>
```

When the request is complete and leaves no open question, state the note and go on
without waiting. The note then goes into `AGENTS.md`: the commands, the layout and
the decisions.

## Design faults to avoid

- A command that holds logic. The second front end then repeats it (`ARC-4`, `ARC-12`).
- A setting for what should be a decision. Each setting is a test case and a text.
- A plugin point before a second user exists. Entry points give this for free when
  it is needed (`CAP-34`).
- A TUI for a tool whose user only reads one result.
- A session, a database or a server "for later". A file that is not needed is not
  created (`ARC-30`).
- A new library for a job that `TC-10` assigns, or the standard library can do.
