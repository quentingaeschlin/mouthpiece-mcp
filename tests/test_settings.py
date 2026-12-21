"""Slice 1: the two Settings, Voice and Model, kept in one shared file (docs/api.md)."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from mouthpiece import tools
from mouthpiece.errors import MouthpieceError
from tests.fakes import FakeComputer

VOICE_NAMES = ["af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", "af_kore", "af_nicole",
               "af_nova", "af_river", "af_sarah", "af_sky", "am_adam", "am_echo", "am_eric",
               "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck", "am_santa", "bf_alice",
               "bf_emma", "bf_isabella", "bf_lily", "bm_daniel", "bm_fable", "bm_george", "bm_lewis"]
DEFAULTS = {"voice": "af_heart", "model": "full"}
EMMA = {"voice": "bf_emma", "model": "full"}
EMMA_SMALL = {"voice": "bf_emma", "model": "small"}
UNKNOWN_VOICE = "Unknown voice 'xx_none'. Valid voices: " + ", ".join(VOICE_NAMES) + "."
UNKNOWN_MODEL = "Unknown model 'medium'. Valid models: full, small."


def computer(where=None):
    return FakeComputer(where or Path(tempfile.mkdtemp())).system()


def current(system):
    reply = tools.voices(system)
    return {"voice": reply["voice"], "model": reply["model"]}


def voiced(system):
    tools.set_voice("bf_emma", system)
    return system


def modelled(system):
    tools.set_model("small", system)
    return system


def refusal(change, name, system):
    try:
        change(name, system)
    except MouthpieceError as exc:
        return str(exc)
    return None


def refused(system):
    refusal(tools.set_voice, "xx_none", system)
    return system


def shared():
    where = Path(tempfile.mkdtemp())
    voiced(computer(where))
    return computer(where)


def stored(system):
    return json.loads((system.config_dir / "settings.json").read_text())


def broken(system):
    system.config_dir.mkdir(parents=True)
    (system.config_dir / "settings.json").write_text("{not json")
    return system


def test_voices_lists_the_english_voices():
    assert (tools.voices(computer())["voices"]) == VOICE_NAMES


def test_settings_start_at_the_defaults():
    assert (current(computer())) == DEFAULTS


def test_set_voice_returns_the_new_voice():
    assert (tools.set_voice("bf_emma", computer())) == {"voice": "bf_emma"}


def test_set_voice_is_read_back():
    assert (current(voiced(computer()))) == EMMA


def test_the_voice_is_shared_by_every_client():
    assert (current(shared())) == EMMA


def test_set_model_returns_the_new_model():
    assert (tools.set_model("small", computer())) == {"model": "small"}


def test_set_model_keeps_the_voice():
    assert (current(modelled(voiced(computer())))) == EMMA_SMALL


def test_unknown_voice_lists_the_valid_names():
    assert (refusal(tools.set_voice, "xx_none", computer())) == UNKNOWN_VOICE


def test_unknown_voice_changes_nothing():
    assert (current(refused(voiced(computer())))) == EMMA


def test_unknown_model_lists_the_valid_names():
    assert (refusal(tools.set_model, "medium", computer())) == UNKNOWN_MODEL


def test_settings_are_one_json_file():
    assert (stored(modelled(voiced(computer())))) == EMMA_SMALL


def test_a_broken_settings_file_reads_as_defaults():
    assert (current(broken(computer()))) == DEFAULTS


def test_set_voice_mends_a_broken_file():
    assert (stored(voiced(broken(computer())))) == EMMA
