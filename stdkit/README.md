# stdkit

The shared library of the tool standard: consoles, errors, host context, the root
app, configuration, password hashes, the model server client, the API factory, the
terminal interface base and the test plugin. `references/library.md` of the standard
is the specification.

```bash
uv sync --all-extras
uv run pytest -q
uv run ruff check
```

A tool depends on it with `stdkit>=0.1`, and on `stdkit[tui]`, `stdkit[api]` and
`stdkit[models]` for the optional front ends and the model client.
