# Behaviour and wording of all front ends

A user who moves from one tool to another finds the same behaviour and the
same words. These rules hold for the command line, the terminal interface and
the browser. The files for each front end add what is specific.

## Common behaviour

- **UI-1** Input that is clearly not complete MUST lead to help, not to an
  error without direction. A command without its arguments shows its help. A
  form that is not complete says which field is missing.
- **UI-2** An action that destroys or overwrites data MUST ask for
  confirmation. The question names the object and the number of items, and
  the safe answer is the default.
- **UI-3** An action that the tool cannot do now MUST stay visible, disabled,
  with the reason. It is not hidden. This holds for a missing external
  program, a capability that is not installed and a selection that does not
  fit. On the command line the command stays in the help, and a call fails with
  `error: <Action> is not available: <cause>.`
- **UI-4** An action that takes time MUST show that it runs, and SHOULD be
  cancellable. The interface stays usable while it runs.
- **UI-5** Each action MUST have one name. The command, the key hint, the
  button and the documentation use it.
- **UI-6** What one front end can do, the other front ends of the same
  capability SHOULD be able to do. A new feature lands in all front ends that
  the capability has.
- **UI-7** A value that the user sees MUST be the same in every front end:
  the same order, the same filter result, the same counts (see `ARC-12`).

## States

Each view that shows data has these states. Each MUST read differently.

- **UI-10** **No data.** The headers stay. The text says that there is
  nothing and how to get something.
- **UI-11** **The filter matched nothing.** The text names the filter and how
  to clear it.
- **UI-12** **Loading.** The text says what is loaded. Old content stays
  visible until the new content is there.
- **UI-13** **Failed.** The text says what failed and what the user can do.
  The rest of the interface stays usable.
- **UI-14** **Not available.** See UI-3.

## Keys

An interactive front end (terminal or browser) uses the same key for the same
action.

- **UI-20** These keys MUST have these meanings where the action exists:

| Key                        | Action                                                            |
| -------------------------- | ----------------------------------------------------------------- |
| `Enter`                    | Open the item under the cursor, or confirm.                       |
| `Esc`                      | Go back one level, close, or cancel. Never destroys data.         |
| `?`                        | Open the help overlay.                                            |
| `↑` `↓` `←` `→`            | Move.                                                             |
| `k` `j` `h` `l`            | Move, where no input field has the focus.                         |
| `PgUp` `PgDn` `Home` `End` | Move by a page, or to the ends.                                   |
| `/`                        | Put the focus into the filter, where it does not have it already. |

- **UI-21** There MUST be one key table per capability. The key handler, the
  hint bar, the help overlay and the controls read it. A key that the user
  changed looks the same in all of them.
- **UI-22** Every action MUST be reachable with the keyboard. In a browser it
  is also reachable with the pointer.
- **UI-23** A hint bar MUST show the keys that work now. When space is short
  it drops hints in a fixed order; movement, `?` and `Esc` stay.
- **UI-24** A help overlay MUST list every key of the current view with the
  name of its action, and states how to close it.

## Wording

- **UI-30** Text for the user MUST be in sentence case, without exclamation
  marks, without "please" and without "successfully". It states facts.
- **UI-31** These words SHOULD be used for these actions:

| Word   | Action                                                         |
| ------ | -------------------------------------------------------------- |
| Open   | Show an item in full.                                          |
| Back   | Return to the previous level.                                  |
| Close  | Leave an overlay.                                              |
| Cancel | Leave without a change.                                        |
| Save   | Write a change.                                                |
| Delete | Destroy an item. "Remove" takes it out of a list and keeps it. An item that exists only as an entry of the list (a bookmark) is removed. |
| Copy   | Put text on the clipboard.                                     |
| Export | Write to a file in another format.                             |
| Filter | Narrow a list. "Search" looks through content.                 |
| Mark   | Select an item for an action on several.                       |
| Retry  | Do a failed action again.                                      |
| Quit   | End the program.                                               |

- **UI-32** Messages SHOULD have these forms:

| Case          | Form                                                  |
| ------------- | ----------------------------------------------------- |
| Error         | `<What> failed: <cause>. <What to do>.`               |
| No data       | `No <items> yet. <How to get some>.`                  |
| No match      | `No <items> match "<filter>". Esc clears the filter.` |
| Not available | `<Action> is not available: <cause>.`                 |
| Confirmation  | `Delete 3 reports? This cannot be undone.`            |
| Done          | `<Count> <items> <done>.` (`3 reports exported.`)     |

- **UI-33** On the command line a message on stderr MUST start with its kind
  in lower case: `error:`, `warning:`, `hint:`. The line of `CLI-35`, which
  only states what was done, has no kind. The part "what to do" of an error goes
  into the `hint` of the `ToolError`.
- **UI-34** A message MUST name the object: the file, the key, the address.
  "Invalid value" alone is not a message.
- **UI-35** A count MUST agree with its noun (`1 file`, `2 files`).
- **UI-36** The texts for the user SHOULD be in one table per capability, not
  spread over the code. A second language is then a second table.
