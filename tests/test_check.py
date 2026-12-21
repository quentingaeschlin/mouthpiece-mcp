"""Slice 4: `mouthpiece-mcp --check` plays the Chime and says one sentence, and reports what it found."""
from __future__ import annotations

import inspect
import platform
import tempfile

from mouthpiece import server
from tests.fakes import FakeComputer

REPORT = ["Mouthpiece check", "Voice: af_heart", "Model: full", "Settings: <folder>/config/settings.json",
          "Model files: <folder>/cache", "Chime: played", "Say: played"]
BUSY = "Another Call is still playing after 60 s; try again in a moment."
SAID = [[("Mouthpiece is working.", "af_heart", "full")], 2]
FAILED = [1, ["Chime: failed: " + BUSY, "Say: failed: " + BUSY]]


def _module_under_test():
    import importlib
    return importlib.import_module("mouthpiece.check")


def checked(busy=False):
    computer = FakeComputer(tempfile.mkdtemp(), busy=busy)
    code, lines = _module_under_test().report(computer.system())
    computer.code, computer.lines = code, [line.replace(str(computer.folder), "<folder>").replace("\\", "/")
                                           for line in lines]
    return computer


def without_system(computer):
    return [line for line in computer.lines if not line.startswith("System: ")]


def said():
    computer = checked()
    return [computer.rendered, len(computer.played)]


def failed():
    computer = checked(True)
    return [computer.code, without_system(computer)[-2:]]


def system_line():
    return [line for line in checked().lines if line.startswith("System: ")]


def test_a_check_that_plays_reports_zero():
    assert (checked().code) == 0


def test_the_report_names_the_settings_and_what_played():
    assert (without_system(checked())) == REPORT


def test_the_report_names_the_system_and_python():
    assert ([line.split(", Python ")[1] for line in system_line()]) == [platform.python_version()]


def test_the_check_chimes_then_says_its_sentence():
    assert (said()) == SAID


def test_a_check_that_cannot_play_reports_one_and_why():
    assert (failed()) == FAILED


def test_the_server_check_prints_the_report_as_it_goes_and_returns_its_code():
    assert (inspect.getsource(server.main).count("code, _lines = check.report(system(), out=")) == 1


def printed_as_it_goes():
    computer = FakeComputer(tempfile.mkdtemp())
    seen = []
    _module_under_test().report(computer.system(), out=seen.append)
    return [line for line in seen if not line.startswith("System: ")]


def test_the_report_is_printed_line_by_line_as_it_goes():
    assert printed_as_it_goes()[-2:] == ["Chime: played", "Say: played"]
