from __future__ import annotations

from typing import ClassVar

from textual.app import ComposeResult

from stdkit.tui import BaseApp, ChoiceScreen, HelpScreen, HintBar, KeyAction, RowList, format_key


class Demo(BaseApp):
    KEYS: ClassVar = [
        KeyAction("mark", "Mark", "m"),
        KeyAction("back", "Back", "escape"),
        KeyAction("quit", "Quit", "q"),
    ]

    def compose_content(self) -> ComposeResult:
        yield RowList(identity=lambda r: r, render_row=str, id="rows")

    def on_ready(self) -> None:
        self.query_one(RowList).show(["a", "b", "c"])
        self.query_one(RowList).focus()

    def action_mark(self) -> None:
        self.query_one(RowList).toggle_mark()


def choice() -> ChoiceScreen:
    return ChoiceScreen("Delete 3?", {"no": "Cancel", "yes": "Delete"})


def test_format_key():
    assert format_key("question_mark") == "?"
    assert format_key("ctrl+q") == "ctrl+q"


async def test_theme_is_ansi_dark_and_hints_show():
    app = Demo()
    async with app.run_test(size=(80, 10)):
        assert app.theme == "ansi-dark"
        assert "? Help" in str(app.query_one(HintBar).render())


async def test_changed_key_is_used_and_shown():
    app = Demo(keys={"mark": "x"})
    async with app.run_test(size=(80, 10)) as pilot:
        assert "x Mark" in str(app.query_one(HintBar).render())
        await pilot.press("x")
        assert app.query_one(RowList).marked == {"a"}


async def test_hints_drop_but_keep_help_when_space_is_short():
    app = Demo()
    async with app.run_test(size=(12, 10)):
        text = str(app.query_one(HintBar).render())
        assert "Help" in text and "Quit" not in text


async def test_cursor_follows_the_record_not_the_row():
    app = Demo()
    async with app.run_test(size=(80, 10)) as pilot:
        rows = app.query_one(RowList)
        await pilot.press("down")
        assert rows.current == "b"
        rows.show(["new", "a", "b", "c"])
        assert rows.current == "b"


async def test_marks_drive_the_selection():
    app = Demo()
    async with app.run_test(size=(80, 10)) as pilot:
        rows = app.query_one(RowList)
        assert rows.selection() == ["a"]
        await pilot.press("down", "m", "down", "m")
        assert rows.selection() == ["b", "c"]


async def test_help_opens_and_esc_closes():
    app = Demo()
    async with app.run_test(size=(80, 20)) as pilot:
        await pilot.press("question_mark")
        assert isinstance(app.screen, HelpScreen)
        await pilot.press("escape")
        assert not isinstance(app.screen, HelpScreen)


async def test_choice_returns_the_id_and_esc_returns_none():
    app = Demo()
    answers = []
    async with app.run_test(size=(80, 20)) as pilot:
        app.push_screen(choice(), answers.append)
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()
        app.push_screen(choice(), answers.append)
        await pilot.pause()
        await pilot.press("down", "enter")
        await pilot.pause()
    assert answers == [None, "yes"]
