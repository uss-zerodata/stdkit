# Versions, CI and releases

Every tool counts its versions in the same way and is tested and released by
the same two GitHub workflows. A version number then means the same thing in
every tool, and a release needs no manual step other than a change of that
number.

## The version number

- **REL-1** The version MUST have three numbers, `<major>.<minor>.<patch>`,
  and be in `pyproject.toml` only. Code reads it from the metadata of the
  distribution (`importlib.metadata.version`).
- **REL-2** A distribution MUST have one version, also when it holds several
  capabilities.
- **REL-3** The numbers MUST have these meanings:

| Level | Changes when                                                                         | Examples                                                                                                                                                                                         |
| ----- | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| patch | Behaviour is corrected. Nothing that a user or a host relies on is added or changed. | A fault is repaired. A message is made clearer. The lower bound of a runtime dependency is raised.                                                                                               |
| minor | Something is added, and all that worked before still works.                          | A new command, option, config key with a default, API route, key binding or capability.                                                                                                          |
| major | A user or a host must change something.                                              | A command, option, config key or API path is removed, renamed or changes its meaning. The capability contract changes. An exit code or a `--json` document changes. `requires-python` is raised. |

- **REL-4** While the major number is `0`, a change that breaks MUST raise
  the minor number, and everything else follows the table. The step to
  `1.0.0` is a decision of the user: it states that the command tree, the
  config keys and the API are stable.
- **REL-5** A pre-release MUST use the suffixes of Python packaging
  (`1.2.0a1`, `1.2.0b1`, `1.2.0rc1`).

## When the version changes

These rules are for the author of a change, and for a coding agent before it
reports a change as finished.

- **REL-10** For every change, the level MUST be decided with the table of
  REL-3, and the decision MUST be told to the user with its reason in one
  sentence ("minor: adds the `export` command").
- **REL-11** A change that alters what the installed tool does MUST raise the
  version in the same change. A patch or a minor step is made without a
  question to the user.
- **REL-12** The major number MUST NOT be raised without a decision of the
  user. Where a change breaks, name what breaks and for whom, and ask.
- **REL-13** These changes MUST NOT raise the version: documents, tests,
  benchmarks, CI, development dependencies, a newer `uv.lock`, and a
  restructure that changes no behaviour.
- **REL-14** The version MUST be changed with `uv version`, not by hand.
  `uv.lock` holds the version too, and `uv sync --locked` fails when the two
  differ.

```bash
uv version --short            # print the version
uv version --bump patch       # 1.4.2 -> 1.4.3
uv version --bump minor       # 1.4.2 -> 1.5.0
uv version 2.0.0              # set it, after the user decided
```

- **REL-15** A version that has no tag `v<version>` is not released yet. A
  further change MUST NOT raise it a second time, unless that change needs a
  higher level. The version is then the one that the highest level gives from
  the last released version.

```bash
git tag --list "v$(uv version --short)"     # empty: this version is pending
```

  Example: the last release is `1.4.2`. A fix made it `1.4.3`, which is
  pending. A second fix leaves `1.4.3`. A new command makes it `1.5.0`.

- **REL-16** A commit subject SHOULD start with the kind of the change, as in
  Conventional Commits: `fix:` for a patch, `feat:` for a minor step,
  `feat!:` or `fix!:` for a change that breaks, and `docs:`, `test:`, `ci:`,
  `refactor:`, `chore:` for changes of REL-13. The release notes are
  generated from these subjects.

## Workflows

- **REL-20** A project MUST have two workflows in `.github/workflows/`:
  `ci.yml`, which tests, and `release.yml`, which releases. It has no other
  workflow for these jobs.
- **REL-21** A workflow MUST use `uv` for all steps, as a developer does
  (`TC-1`). `astral-sh/setup-uv` installs it and the Python that
  `requires-python` asks for.
- **REL-22** An action MUST be referenced by its major version (`@v7`) where its
  maker publishes that tag, and by an exact version (`@v10.3.3`) where the maker
  does not. `astral-sh/setup-uv` publishes no major tag since version 8. An action
  SHOULD be one of GitHub or of the maker of a tool in the toolchain.
  A release is created with the `gh` command, not with an action of a third
  party.
- **REL-23** A workflow MUST state its `permissions`. The default is
  `contents: read`; only the release job has `contents: write`.
- **REL-24** A workflow MUST NOT need a secret other than the token that
  GitHub provides.

### `ci.yml`

- **REL-30** CI MUST run on every push to the main branch, on every pull
  request, and when `release.yml` calls it.
- **REL-31** CI MUST run these steps, in this order, on `ubuntu-latest`:

```bash
uv sync --locked --all-extras
uv run ruff check
uv run pytest -q
```

- **REL-32** `--locked` MUST be used, not `--frozen`. It fails when `uv.lock`
  does not fit `pyproject.toml`.
- **REL-33** A project with generated files that are committed (`COD-31`)
  MUST generate them again in CI and fail on a difference.
- **REL-34** A system package that the tests need MUST be installed in a
  step before `uv sync`, with the list of packages in the workflow.

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
  workflow_call:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.3.3
        with:
          enable-cache: true
      - run: uv sync --locked --all-extras
      - run: uv run ruff check
      - run: uv run pytest -q
      # A project with generated files adds, per kind of file:
      # - run: <the command that generates them>
      # - run: git diff --exit-code -- <their folder>
```

### `release.yml`

- **REL-40** A release MUST be made by a push to the main branch whose
  version has no tag `v<version>`. A push that keeps the version releases
  nothing. There is no manual step and no tag that a person creates.
- **REL-41** The release workflow MUST call `ci.yml` and continue only when
  it passes. A version that fails its tests is not released.
- **REL-42** The workflow MUST build the wheel and the source distribution
  with `uv build`, and create a GitHub release with the tag `v<version>`, the
  title `<tool> <version>`, both files, and generated notes.
- **REL-43** A version with a pre-release suffix MUST be marked as a
  pre-release.
- **REL-44** Releases MUST NOT run at the same time (`concurrency`), and a
  running release is not cancelled.

```yaml
name: Release

on:
  push:
    branches: [main]

permissions:
  contents: read

concurrency:
  group: release
  cancel-in-progress: false

jobs:
  version:
    runs-on: ubuntu-latest
    outputs:
      version: ${{ steps.read.outputs.version }}
      new: ${{ steps.read.outputs.new }}
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0 # all tags
      - uses: astral-sh/setup-uv@v10.3.3
      - id: read
        run: |
          version=$(uv version --short)
          echo "version=$version" >> "$GITHUB_OUTPUT"
          if git rev-parse -q --verify "refs/tags/v$version" >/dev/null; then
            echo "new=false" >> "$GITHUB_OUTPUT"
          else
            echo "new=true" >> "$GITHUB_OUTPUT"
          fi

  ci:
    needs: version
    if: needs.version.outputs.new == 'true'
    uses: ./.github/workflows/ci.yml

  release:
    needs: [version, ci]
    runs-on: ubuntu-latest
    permissions:
      contents: write # the tag and the release
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.3.3
      - run: uv build
      - env:
          GH_TOKEN: ${{ github.token }}
          VERSION: ${{ needs.version.outputs.version }}
        run: |
          flags=()
          if [[ "$VERSION" =~ (a|b|rc)[0-9]+$ ]]; then flags+=(--prerelease); fi
          gh release create "v$VERSION" dist/*.whl dist/*.tar.gz \
            --target "$GITHUB_SHA" \
            --title "${GITHUB_REPOSITORY#*/} $VERSION" \
            --generate-notes "${flags[@]}"
```

## Installation of a release

- **REL-50** The `README.md` of a project MUST give the command that installs
  the newest release, and the one that installs a given version:

```bash
uv tool install git+https://github.com/<owner>/<tool>
uv tool install git+https://github.com/<owner>/<tool>@v1.4.2
```

- **REL-51** A tool that depends on another tool or on the shared library
  MUST name a lower bound that is a released version (`TC-20`).
