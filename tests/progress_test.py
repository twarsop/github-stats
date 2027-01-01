import io

from progress import *

class FakeTerminal(io.StringIO):
    def isatty(self):
        return True

def test_update_shows_percentage_and_status():
    terminal = FakeTerminal()

    Progress(terminal).update(1, 4, "Reading")

    assert terminal.getvalue() == f"{CLEAR_LINE}[{'#' * 7}{'-' * 23}]  25% Reading"

def test_update_nothing_to_do_shows_complete():
    terminal = FakeTerminal()

    Progress(terminal).update(0, 0, "Reading")

    assert "100%" in terminal.getvalue()

def test_update_is_cut_to_terminal_width(monkeypatch):
    monkeypatch.setenv("COLUMNS", "50")
    terminal = FakeTerminal()

    Progress(terminal).update(1, 2, "x" * 100)

    assert len(terminal.getvalue()) == len(CLEAR_LINE) + 49

def test_log_prints_message_then_redraws_bar():
    terminal = FakeTerminal()
    progress = Progress(terminal)
    progress.update(1, 2, "Reading")
    bar = terminal.getvalue()

    progress.log("Warning")

    assert terminal.getvalue() == f"{bar}{CLEAR_LINE}Warning\n{bar}"

def test_not_a_terminal_only_prints_messages():
    stream = io.StringIO()
    progress = Progress(stream)

    progress.update(1, 2, "Reading")
    progress.log("Warning")
    progress.clear()

    assert stream.getvalue() == "Warning\n"
