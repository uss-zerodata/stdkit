# Tests

## Layout

- **TST-1** Tests MUST be `tests/test_<module>.py`, one file per module that
  it covers. A distribution with several capabilities has
  `tests/<capability>/`.
- **TST-2** Fixtures that several files use MUST be in `conftest.py`. Data
  files are in `tests/fixtures/`.
- **TST-3** Anything slow, or anything that works on a corpus, MUST be in
  `benchmarks/`, outside `testpaths`.

## Isolation

- **TST-10** A test MUST NOT touch the network, a real external program or the
  files of the user. `TST-24` is the one exception.
- **TST-11** Every test MUST run with a private home for config, state and
  cache (`stdkit.testing` sets `XDG_*` for each test).
- **TST-12** Input from outside MUST be put in at a seam:
  `httpx.MockTransport` for HTTP, fixture text for a system file, a stub
  script for an external program (its path is a setting, `ARC-23`), a fake
  class for a backend. A test of a command replaces the seam with
  `monkeypatch.setattr` on the owner function that `cli.py` imported, and a
  `functools.partial` that binds the fake transport. A question is tested with
  `invoke(..., input="y\n", terminal=True)`.
- **TST-13** The seam SHOULD be designed when the code is written. A core
  function that takes its input as arguments needs no patching.
- **TST-14** Data of a real person, customer or system MUST NOT be committed.
  Fixtures are synthetic.

## What to test

- **TST-20** A test SHOULD test behaviour, not wording. Tests of presentation
  are the exception.
- **TST-21** A rule that breaks without a sign MUST have a test: the layers
  (`ARC-5`), the list of user-only settings (`CFG-21`), the parity of the
  front ends (`UI-7`), the contrast of the colours (`WEB-23`).
- **TST-22** A command MUST be tested through the Typer app
  (`stdkit.testing.invoke`), with stdout and stderr apart, so that `CLI-30`
  is tested with it.
- **TST-23** A terminal interface MUST be tested with `app.run_test()`, an
  API with FastAPI's `TestClient`.
- **TST-24** A test MUST prove that `uv.lock` is current
  (`uv lock --check --offline`), so that the fault is found before CI finds it.

## Before a change is finished

- **TST-30** `uv run ruff check` MUST be clean and `uv run pytest -q` MUST
  pass.
- **TST-31** The entry point that the change affects MUST be run once by
  hand.
- **TST-32** The version MUST be decided, and raised when the change calls
  for it (`REL-10` to `REL-15`).
