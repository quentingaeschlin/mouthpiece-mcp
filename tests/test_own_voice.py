"""A client's own Voice: MOUTHPIECE_VOICE in its MCP config, over the shared Setting (docs/api.md)."""
from __future__ import annotations

import json
import tempfile

import pytest

from mouthpiece import check, settings, tools
from mouthpiece.errors import MouthpieceError
from tests.fakes import FakeComputer

UNKNOWN = ("MOUTHPIECE_VOICE is 'xx_none', which is not a voice. Valid voices: "
           + ", ".join(settings.VOICES) + ".")


@pytest.fixture()
def own(monkeypatch):
    monkeypatch.setenv("MOUTHPIECE_VOICE", "am_michael")


@pytest.fixture()
def unknown(monkeypatch):
    monkeypatch.setenv("MOUTHPIECE_VOICE", "xx_none")


def fresh():
    return FakeComputer(tempfile.mkdtemp())


def refused_say():
    computer = fresh()
    try:
        tools.say("Hi.", "done", computer.system())
    except MouthpieceError as exc:
        return [str(exc), computer.rendered]
    return None


def shared_and_mine():
    system = fresh().system()
    tools.set_voice("bf_emma", system)
    shared = json.loads((system.config_dir / "settings.json").read_text())["voice"]
    return [shared, tools.voices(system)["voice"]]


def test_a_client_with_its_own_voice_speaks_in_it(own):
    computer = fresh()
    tools.say("Hi.", "done", computer.system())
    assert [voice for _, voice, _ in computer.rendered] == ["am_michael"]


def test_say_returns_the_clients_own_voice(own):
    assert tools.say("Hi.", "done", fresh().system()) == {"played": "say", "voice": "am_michael"}


def test_voices_says_where_the_voice_comes_from(own):
    reply = tools.voices(fresh().system())
    assert [reply["voice"], reply["voice_set_by"]] == ["am_michael", "MOUTHPIECE_VOICE"]


def test_without_its_own_voice_voices_names_no_source(monkeypatch):
    monkeypatch.delenv("MOUTHPIECE_VOICE", raising=False)
    assert "voice_set_by" not in tools.voices(fresh().system())


def test_set_voice_changes_the_shared_voice_not_the_clients_own(own):
    assert shared_and_mine() == ["bf_emma", "am_michael"]


def test_an_unknown_own_voice_is_an_error_and_renders_nothing(unknown):
    assert refused_say() == [UNKNOWN, []]


def test_the_check_names_the_clients_own_voice(own):
    assert "Voice: am_michael, from MOUTHPIECE_VOICE" in check.report(fresh().system())[1]


def test_the_check_reports_an_unknown_own_voice(unknown):
    code, lines = check.report(fresh().system())
    assert [code, lines[-1]] == [1, "Settings: failed: " + UNKNOWN]
