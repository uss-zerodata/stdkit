from __future__ import annotations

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
