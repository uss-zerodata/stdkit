from __future__ import annotations

import pytest
from rich.table import Table

from stdkit import console


def test_table_on_a_pipe_cuts_no_cell(capsys):
    rows = Table("name", "value")
    rows.add_row("h" * 120, "y" * 120)
    console.table(rows)
    text = capsys.readouterr().out
    assert "h" * 120 in text and "y" * 120 in text


def test_message_is_not_wrapped_on_a_pipe(capsys):
    console.error("/a/very/long/path/" * 20)
    assert len(capsys.readouterr().err.splitlines()) == 1


def test_no_colour_on_a_pipe(capsys):
    console.out.print("[red]x[/red]")
    assert capsys.readouterr().out == "x\n"


def test_escape_keeps_brackets(capsys):
    console.out.print(console.escape("[red]x"))
    assert capsys.readouterr().out == "[red]x\n"


def asking_app():
    import typer

    from stdkit.cli import root_app

    app = root_app("demo", help="A demo.")

    @app.command()
    def wipe(yes: bool = False) -> None:
        if console.confirm("Delete 3 reports? This cannot be undone.", yes=yes):
            console.info("3 reports deleted.")
        else:
            console.info("Nothing deleted.")

    return app, typer


def test_confirm_with_no_terminal_fails_and_names_the_option():
    from stdkit.testing import invoke

    result = invoke(asking_app()[0], "wipe", input="y\n")
    assert result.exit_code == 2
    assert "--yes" in result.stderr
    assert "deleted." not in result.stderr


def test_confirm_on_a_terminal_reads_the_answer_and_no_is_the_default():
    from stdkit.testing import invoke

    app = asking_app()[0]
    assert "3 reports deleted." in invoke(app, "wipe", input="y\n", terminal=True).stderr
    declined = invoke(app, "wipe", input="\n", terminal=True)
    assert "Nothing deleted." in declined.stderr and declined.exit_code == 0


def test_option_skips_the_question():
    from stdkit.testing import invoke

    assert "3 reports deleted." in invoke(asking_app()[0], "wipe", "--yes").stderr


def test_status_on_a_pipe_prints_nothing(capsys):
    with console.status("Pushing"):
        pass
    assert capsys.readouterr().err == ""


def question_app():
    from stdkit.cli import root_app

    app = root_app("demo", help="A demo.")

    @app.command()
    def token() -> None:
        value = console.ask_hidden("Value for api_token:", source="as an argument")
        console.line(f"got {value!r}")

    @app.command()
    def host() -> None:
        index = console.choose("Which host?", ["alpha", "beta"], option="HOST")
        if index is None:
            console.info("Nothing changed.")
        else:
            console.line(["alpha", "beta"][index])

    return app


def test_ask_hidden_reads_the_answer_and_keeps_it_off_stderr():
    from stdkit.testing import invoke

    result = invoke(question_app(), "token", input="s3cret\n", terminal=True)
    assert result.exit_code == 0
    assert result.stdout == "got 's3cret'\n"
    assert "Value for api_token:" in result.stderr and "s3cret" not in result.stderr


def test_ask_hidden_with_no_terminal_names_the_other_way():
    from stdkit.testing import invoke

    result = invoke(question_app(), "token", input="s3cret\n")
    assert result.exit_code == 2
    assert "as an argument" in result.stderr and "got" not in result.stdout


def test_choose_returns_the_item_and_lists_the_options_on_stderr():
    from stdkit.testing import invoke

    result = invoke(question_app(), "host", input="2\n", terminal=True)
    assert result.exit_code == 0 and result.stdout == "beta\n"
    assert "1) alpha" in result.stderr and "2) beta" in result.stderr


def test_choose_with_no_answer_changes_nothing():
    from stdkit.testing import invoke

    result = invoke(question_app(), "host", input="\n", terminal=True)
    assert result.exit_code == 0 and result.stdout == ""
    assert "Nothing changed." in result.stderr


@pytest.mark.parametrize("answer", ["3", "0", "x", "-1"])
def test_choose_refuses_an_answer_outside_the_list(answer):
    from stdkit.testing import invoke

    result = invoke(question_app(), "host", input=f"{answer}\n", terminal=True)
    assert result.exit_code == 2
    assert f"{answer} is not one of 1-2" in result.stderr


def test_choose_with_no_terminal_names_the_argument():
    from stdkit.testing import invoke

    result = invoke(question_app(), "host", input="1\n")
    assert result.exit_code == 2 and "HOST" in result.stderr


def test_stdin_is_terminal_follows_invoke():
    import typer

    from stdkit.testing import invoke

    app = typer.Typer()

    @app.command()
    def ask() -> None:
        console.line(str(console.stdin_is_terminal()))

    assert invoke(app, terminal=True).stdout == "True\n"
    assert invoke(app).stdout == "False\n"


def test_line_writes_the_text_exactly(capsys):
    value = "a:smile:b\tc\rd [red]x"
    console.line(value)
    assert capsys.readouterr().out == value + "\n"


def test_messages_keep_emoji_codes(capsys):
    console.error("path /x/:bug:/y")
    assert capsys.readouterr().err == "error: path /x/:bug:/y\n"
