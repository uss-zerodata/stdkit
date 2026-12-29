# Configuration

## Files

- **CFG-1** The format MUST be TOML. Files are read with `tomllib`.
- **CFG-2** The user config file MUST be
  `platformdirs.user_config_path(<app>) / "config.toml"`. State goes to
  `user_state_path(<app>)`, caches go to `user_cache_path(<app>)`. `<app>` is
  the name of the host (see `capability.md`), so a mounted capability reads
  the file of its host.
- **CFG-3** Each capability MUST read one table, named after the capability.
  The table has the same name and the same keys alone and mounted, so that a
  user can copy it from one config file to another.

```toml
[inventory]
report_format = "pdf"

[inventory.keys]
open = "enter"

[model_server]
base_url = "http://localhost:11434"
```

- **CFG-4** A table that several capabilities read MUST have one settings
  model in one place, and its own table name.
- **CFG-5** Keys MUST be `snake_case` and equal to the field names of the
  model.

## The settings model

- **CFG-10** A capability MUST describe its table with one pydantic model
  named `Settings`, in `config.py`, with `extra="forbid"`. Every field has a
  default and a `description`.
- **CFG-11** A missing file MUST mean defaults. A file that cannot be parsed,
  an unknown key or a value of the wrong type MUST be an error that names the
  key and the file. It is never ignored.
- **CFG-12** A core module MUST NOT load the file. A front end loads it
  (`stdkit.config.load_settings`). The core takes `Settings`, or plain values,
  as arguments.
- **CFG-13** The example file, the output of `config show`, a settings screen
  and the reference text of the settings MUST be generated from the model.
  None of them is written by hand.

## Layers

- **CFG-20** A tool that works on a folder of files SHOULD read a project
  config: a file `<app>.toml` in that folder or the nearest parent. It has
  the same tables as the user config and wins over it.
- **CFG-21** A setting that decides **where data is sent** (a server address,
  a key) or **who can connect** (a listen address, a password) MUST be
  user-only. It is marked in the model (`stdkit.config.UserOnly`), read from
  the user config only, and an error in a project config. A project file
  travels with the data, and its author is not always the user.
- **CFG-22** The order MUST be: command line option, project config, user
  config, default. `config show` states the source of each value.

## Writing

- **CFG-30** A config file MUST be written only by an explicit action of the
  user: a `config` command or the save of a settings screen. No file is created
  on the first run or on import.
- **CFG-31** All values MUST be checked before the file is written. One bad
  value leaves the file as it was.
- **CFG-32** The file MUST be written beside the target and renamed, so that
  an interrupted write cannot leave half a file.
- **CFG-33** The file MUST be edited, not generated again. The comments of
  the user, the order of the keys and the layout stay (`tomlkit`).
- **CFG-34** A value that is set back to its default SHOULD be removed from
  the file. A later change of that default then reaches the user.

`stdkit.config.write_settings` implements CFG-31 to CFG-34.

## Secrets

- **CFG-40** A secret (a key, a token, a password) MUST be a `SecretStr`
  field. It is user-only (CFG-21).
- **CFG-41** A config file that holds a secret MUST be written with mode
  `0600`.
- **CFG-42** A secret MUST NOT be sent to a front end, written to a log or put
  into an error message. A settings screen shows that a secret is set, not
  the secret.
- **CFG-43** A password that the tool checks MUST be stored as a salted hash
  (`hashlib.scrypt`) and compared with `hmac.compare_digest`
  (`stdkit.secrets`).

## Key bindings and colours

- **CFG-50** The key bindings of a terminal interface MUST be a table
  `[<capability>.keys]`, and its colours a table `[<capability>.theme]`
  (see `tui.md`). Both are fields of `Settings`, with the same rules as every
  other setting.
