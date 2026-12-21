"""An agent's own Voice, set by asking the agent: set_voice(name, just_this_agent=True), kept under
the client's name from the MCP handshake (docs/api.md)."""
from __future__ import annotations

import json
import tempfile
from types import SimpleNamespace

import pytest

from mouthpiece import server, settings, tools
from mouthpiece.errors import MouthpieceError
from tests.fakes import FakeComputer

NO_NAME = ("This client does not give its name, so it cannot have a voice of its own here. Set "
           "MOUTHPIECE_VOICE in its MCP configuration instead.")
UNKNOWN = "Unknown voice 'xx_none'. Valid voices: " + ", ".join(settings.VOICES) + "."


@pytest.fixture(autouse=True)
def no_env_voice(monkeypatch):
    monkeypatch.delenv("MOUTHPIECE_VOICE", raising=False)


def system():
    return FakeComputer(tempfile.mkdtemp()).system()


def spoken_by(computer_system, client):
    """The voice `client` speaks in on this computer."""
    return tools.voices(computer_system, client)["voice"]


def michael_for_code():
    here = system()
    tools.set_voice("am_michael", here, just_this_agent=True, client="claude-code")
    return here


def test_an_agent_given_its_own_voice_speaks_in_it():
    computer = FakeComputer(tempfile.mkdtemp())
    here = computer.system()
    tools.set_voice("am_michael", here, just_this_agent=True, client="claude-code")
    tools.say("Hi.", "done", here, client="claude-code")
    assert [voice for _, voice, _ in computer.rendered] == ["am_michael"]


def test_the_other_agents_keep_the_shared_voice():
    assert spoken_by(michael_for_code(), "cursor") == "af_heart"


def test_set_voice_for_this_agent_returns_whose_voice_it_is():
    assert tools.set_voice("am_michael", system(), just_this_agent=True, client="claude-code") == {
        "voice": "am_michael", "for": "claude-code"}


def test_changing_the_shared_voice_leaves_an_agents_own_alone():
    here = michael_for_code()
    tools.set_voice("bf_emma", here)
    assert [spoken_by(here, "claude-code"), spoken_by(here, "cursor")] == ["am_michael", "bf_emma"]


def test_voices_says_the_shared_voice_and_where_this_agents_comes_from():
    reply = tools.voices(michael_for_code(), "claude-code")
    assert [reply["voice"], reply["shared_voice"], reply["voice_set_by"]] == [
        "am_michael", "af_heart", "set_voice for this agent"]


def test_the_name_shared_gives_the_agent_the_shared_voice_again():
    here = michael_for_code()
    tools.set_voice("shared", here, just_this_agent=True, client="claude-code")
    assert [spoken_by(here, "claude-code"), "voice_set_by" in tools.voices(here, "claude-code")] == [
        "af_heart", False]


def test_an_agent_without_a_name_cannot_have_its_own_voice():
    here = system()
    with pytest.raises(MouthpieceError) as caught:
        tools.set_voice("am_michael", here, just_this_agent=True, client=None)
    assert [str(caught.value), (here.config_dir / "settings.json").exists()] == [NO_NAME, False]


def test_an_unknown_voice_for_this_agent_changes_nothing():
    here = michael_for_code()
    with pytest.raises(MouthpieceError) as caught:
        tools.set_voice("xx_none", here, just_this_agent=True, client="claude-code")
    assert [str(caught.value), spoken_by(here, "claude-code")] == [UNKNOWN, "am_michael"]


def test_mouthpiece_voice_in_the_config_wins_over_an_agents_own(monkeypatch):
    here = michael_for_code()
    monkeypatch.setenv("MOUTHPIECE_VOICE", "bm_george")
    reply = tools.voices(here, "claude-code")
    assert [reply["voice"], reply["voice_set_by"]] == ["bm_george", "MOUTHPIECE_VOICE"]


def test_own_voices_are_kept_when_the_model_changes():
    here = michael_for_code()
    tools.set_model("small", here)
    assert json.loads((here.config_dir / "settings.json").read_text())["own"] == {
        "claude-code": "am_michael"}


def test_a_broken_list_of_own_voices_reads_as_none():
    here = system()
    here.config_dir.mkdir(parents=True)
    (here.config_dir / "settings.json").write_text('{"voice": "bf_emma", "own": ["oops"]}')
    assert spoken_by(here, "claude-code") == "bf_emma"


def ctx_of(name):
    info = SimpleNamespace(name=name) if name else None
    params = SimpleNamespace(client_info=info) if info else None
    return SimpleNamespace(session=SimpleNamespace(client_params=params))


def test_the_server_knows_the_client_by_its_handshake_name():
    assert [server.client_of(ctx_of("claude-code")), server.client_of(ctx_of(None))] == [
        "claude-code", None]


class NoRequest:
    @property
    def session(self):
        raise ValueError("Context is not available outside of a request")


def test_a_context_that_cannot_answer_gives_no_name():
    assert server.client_of(NoRequest()) is None


def test_voices_answers_through_the_server_with_the_context_passed_in():
    import asyncio
    found = asyncio.run(server.app.call_tool("voices", {}))
    assert "af_heart" in str(found)
