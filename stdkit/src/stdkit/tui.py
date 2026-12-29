"""The base of a terminal interface: app, key table, hint bar, help, row list and choices.

It holds the look of `tui.md` and no screen of a capability. Textual is imported only by
code that imports this module (LIB-5).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import ClassVar

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option

_KEY_NAMES = {
    "question_mark": "?",
    "slash": "/",
    "escape": "Esc",
    "enter": "Enter",
    "space": "Space",
    "tab": "Tab",
    "shift+tab": "Shift+Tab",
    "pageup": "PgUp",
    "pagedown": "PgDn",
    "home": "Home",
    "end": "End",
    "up": "↑",
    "down": "↓",
    "left": "←",
    "right": "→",
}
# UI-23: these hints stay when space is short.
_KEPT_ACTIONS = ("help", "back", "up", "down")


def format_key(key: str) -> str:
    """One spelling of a key for hints and help."""
    return _KEY_NAMES.get(key, key)


@dataclass(frozen=True)
class KeyAction:
    action: str
    label: str
    key: str


class KeyTable:
    """Action to key, for one capability. It is the only source of keys (UI-21)."""

    def __init__(
        self, actions: Sequence[KeyAction], overrides: Mapping[str, str] | None = None
    ) -> None:
        overrides = dict(overrides or {})
        names = {item.action for item in actions}
        if unknown := set(overrides) - names:
            raise ValueError(f"Unknown key actions: {sorted(unknown)}")
        self.actions = [
            KeyAction(item.action, item.label, overrides.get(item.action, item.key))
            for item in actions
        ]

    def __iter__(self):
        return iter(self.actions)


class HintBar(Static):
    """The keys that work now. It drops hints from the end when space is short."""

    DEFAULT_CSS = "HintBar { height: 1; background: transparent; color: ansi_default; }"

    def __init__(self, keys: KeyTable) -> None:
        super().__init__("", markup=False)
        self._keys = keys

    def on_mount(self) -> None:
        self.refresh_hints()

    def on_resize(self) -> None:
        self.refresh_hints()

    def refresh_hints(self) -> None:
        available = [
            item for item in self._keys if self.app.check_action(item.action, ()) is not False
        ]
        kept = [item for item in available if item.action in _KEPT_ACTIONS]
        rest = [item for item in available if item.action not in _KEPT_ACTIONS]
        shown = kept + rest
        width = self.size.width or self.app.size.width
        text = _join(shown)
        while len(text) > width and rest:
            rest.pop()
            shown = kept + rest
            text = _join(shown)
        self.update(Text(text))


def _join(items: Sequence[KeyAction]) -> str:
    return "  ".join(f"{format_key(item.key)} {item.label}" for item in items)


class HelpScreen(ModalScreen[None]):
    """Every key of the view with the name of its action (UI-24)."""

    BINDINGS: ClassVar = [Binding("escape", "dismiss", "Close")]
    DEFAULT_CSS = """
    HelpScreen { align: center middle; background: transparent; }
    HelpScreen Static { width: auto; height: auto; padding: 1 2; border: round ansi_default;
                        background: transparent; color: ansi_default; }
    """

    def __init__(self, keys: KeyTable) -> None:
        super().__init__()
        self._keys = keys

    def compose(self) -> ComposeResult:
        rows = [f"{format_key(item.key):<10} {item.label}" for item in self._keys]
        yield Static(Text("\n".join([*rows, "", "Esc closes this help."])), markup=False)


class ChoiceScreen(ModalScreen[str | None]):
    """A choice or a confirmation as an OptionList (TUI-43). The safe answer is first (UI-2)."""

    BINDINGS: ClassVar = [Binding("escape", "cancel", "Cancel")]
    DEFAULT_CSS = """
    ChoiceScreen { align: center middle; background: transparent; }
    ChoiceScreen Static { width: auto; background: transparent; color: ansi_default; }
    ChoiceScreen OptionList { width: auto; height: auto; background: transparent; }
    """

    def __init__(self, question: str, choices: Mapping[str, str]) -> None:
        super().__init__()
        self._question = question
        self._choices = dict(choices)

    def compose(self) -> ComposeResult:
        yield Static(Text(f"{self._question}\nEsc cancels."), markup=False)
        yield OptionList(*[Option(text, id=key) for key, text in self._choices.items()])

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)

    def action_cancel(self) -> None:
        self.dismiss(None)


class RowList[T](OptionList):
    """A list whose cursor and marks follow a record by its identity (TUI-42)."""

    DEFAULT_CSS = """
    RowList { background: transparent; color: ansi_default; border: none; height: 1fr; }
    RowList > .option-list--option-highlighted { text-style: reverse;
                                                 background: transparent; color: ansi_default; }
    """

    def __init__(
        self,
        *,
        identity: Callable[[T], str],
        render_row: Callable[[T], str],
        id: str | None = None,
    ) -> None:
        super().__init__(id=id)
        self._identity = identity
        self._render_row = render_row
        self._records: dict[str, T] = {}
        self.marked: set[str] = set()

    def show(self, records: Sequence[T]) -> None:
        """Build the view again. The cursor stays on its record, when the record stays."""
        keep = self.current_id
        self._records = {self._identity(record): record for record in records}
        self.marked &= set(self._records)
        self.clear_options()
        self.add_options(
            [Option(self._row(key, record), id=key) for key, record in self._records.items()]
        )
        if keep in self._records:
            self.highlighted = self.get_option_index(keep)
        elif self._records:
            self.highlighted = 0

    def _row(self, key: str, record: T) -> Text:
        text = Text(f"{'*' if key in self.marked else ' '} {self._render_row(record)}")
        text.no_wrap = True
        return text

    @property
    def current_id(self) -> str | None:
        if self.highlighted is None or not self.option_count:
            return None
        return self.get_option_at_index(self.highlighted).id

    @property
    def current(self) -> T | None:
        key = self.current_id
        return None if key is None else self._records[key]

    def selection(self) -> list[T]:
        """The marked records, or the record under the cursor when none is marked (TUI-34)."""
        if self.marked:
            return [record for key, record in self._records.items() if key in self.marked]
        return [] if self.current is None else [self.current]

    def toggle_mark(self) -> None:
        key = self.current_id
        if key is None:
            return
        self.marked.symmetric_difference_update({key})
        self.replace_option_prompt(key, self._row(key, self._records[key]))


class BaseApp(App[None]):
    """Theme, base styles, hint bar and `?` help. A subclass adds `compose_content`."""

    ENABLE_COMMAND_PALETTE = False
    CSS = """
    Screen { background: transparent; color: ansi_default; }
    """
    # The default keys of a subclass, as KeyAction entries (UI-21).
    KEYS: ClassVar[Sequence[KeyAction]] = ()

    def __init__(self, keys: Mapping[str, str] | None = None) -> None:
        super().__init__()
        table = [KeyAction("help", "Help", "question_mark"), *self.KEYS]
        self.keys = KeyTable(table, keys)

    def on_mount(self) -> None:
        self.theme = "ansi-dark"
        for item in self.keys:
            self.bind(item.key, item.action, description=item.label, show=False)

    def compose(self) -> ComposeResult:
        yield from self.compose_content()
        yield HintBar(self.keys)

    def compose_content(self) -> ComposeResult:
        return iter(())

    def action_help(self) -> None:
        self.push_screen(HelpScreen(self.keys))

    def action_noop(self) -> None:
        """A key that a widget handles still has a row in the key table."""
