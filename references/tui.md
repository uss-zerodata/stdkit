# Terminal interface

A terminal interface is for a user who explores or acts on data. A command
that prints and stops does not get one. `interface.md` holds the rules for
states, keys and wording; this file adds what is specific to the terminal.

## Packaging

- **TUI-1** The interface MUST be in `tui/`, read the core or the session,
  and be imported only by the command that starts it.
- **TUI-2** The app MUST be a subclass of `stdkit.tui.BaseApp`, which sets
  the theme, the base styles, the hint bar and the help overlay.

## Look

- **TUI-10** The theme MUST be `ansi-dark`. The interface takes the colours
  of the terminal.
- **TUI-11** Regions MUST be separated with thin rules (`border-bottom`), not
  with background shades. Under an ANSI theme all shades are the background
  of the terminal.
- **TUI-12** There MUST be no filled bands. Each widget, with its component
  classes, has `background: transparent` and an explicit `color:`.
- **TUI-13** Text MUST be styled with ANSI colour names from the
  `[<capability>.theme]` table. No hex colours.
- **TUI-14** The selected row MUST use `text-style: reverse`.
- **TUI-15** A row MUST NOT wrap. It is clipped to the width, and the part
  that matched stays in view.
- **TUI-16** The screen MUST have this order from top to bottom: the input or
  title line, the content, the status line, the hint bar.

## Patterns

A terminal interface follows one of two patterns. The project chooses and
records the choice.

### Filter pattern

For a tool whose main action is to find an item in a large list.

- **TUI-20** The filter field MUST keep the focus. The user types at any time
  to narrow the list.
- **TUI-21** Actions MUST be on keys with a modifier (`ctrl+…`, `alt+…`),
  because a plain letter belongs to the filter.
- **TUI-22** `?` in an empty filter field MUST open the help overlay.
- **TUI-23** A filter MUST belong to a level. A level that is opened starts
  with an empty filter. `Esc` returns to the previous level with its filter
  and its cursor.
- **TUI-24** `Esc` on the first level with a filter MUST clear the filter.
  `ctrl+q` quits.

### Action pattern

For a tool whose main action is to work on items: review, decide, edit, start
jobs. The screen is lists and panels.

- **TUI-30** The focus MUST be on a list or a panel. Actions are on plain
  letters, and the letter SHOULD be the first letter of the name of the
  action.
- **TUI-31** `Tab` and `Shift+Tab` MUST move the focus between panels. The
  panel with the focus is marked by its rule or title, not by a fill.
- **TUI-32** `/` MUST open a filter for the list with the focus. `Enter`
  keeps the filter and returns to the list; `Esc` clears it.
- **TUI-33** `q` MUST quit from the first level, and `Esc` goes back from
  every other level.
- **TUI-34** `Space` SHOULD mark the item under the cursor. An action then
  applies to the marked items, or to the item under the cursor when none is
  marked.

### Both patterns

- **TUI-40** Each axis of movement MUST have one pair of keys and its vim
  twin. There is no second pair that does the same.
- **TUI-41** Key bindings MUST be read from `[<capability>.keys]` and shown
  through `stdkit.tui.format_key`.
- **TUI-42** The cursor and the marks MUST follow a record by its identity,
  not by its row number. A view is built again on each change, and a row
  number is then wrong.
- **TUI-43** A choice in a modal MUST be an `OptionList`, not a stack of
  buttons. The modal states how to leave it.
- **TUI-44** New data SHOULD annotate the list that already shows its
  subject. Check that before a new section or tab is added.
- **TUI-45** Lists that behave in the same way MUST share one base class for
  the cursor and the marks (`stdkit.tui.RowList`), and one function returns
  the list that is on screen. `query_one` on the base class is not used; it
  matches every list.

## Engineering

- **TUI-50** The event loop MUST NOT block. Disk access, parsing, search and
  network calls run in `@work(thread=True, exclusive=True, group=...)`.
- **TUI-51** A job that was replaced by a newer one MUST stop itself. It
  compares a generation counter that it received with the current one.
- **TUI-52** A callback from a thread (`call_from_thread`) MUST guard against
  a screen that is gone (`except NoMatches: return`).
- **TUI-53** Arguments of a thread worker MUST be cheap to `repr`. Textual
  calls `repr` on them.
- **TUI-54** A program that takes the terminal and returns (an editor) MUST
  run inside `App.suspend()`. The session stays. Afterwards the caches that
  the program can have made stale are dropped and the view is built again.
- **TUI-55** A program with its own window MUST be started detached. Nothing
  is suspended.
- **TUI-56** An action that ends the session (change of directory, print to
  stdout) MUST set an exit request, and runs after `app.run()` has returned.
  This is also the fallback where the driver cannot suspend.
- **TUI-57** A binding with `priority=True` fires through every modal. It
  MUST be limited with `check_action`.
- **TUI-58** A server that runs beside the interface MUST have its loggers
  and its signal handling turned off. The interface owns the terminal and
  `SIGINT`.
- **TUI-59** The interface MUST be tested with
  `async with app.run_test() as pilot`. A test needs no real terminal.
