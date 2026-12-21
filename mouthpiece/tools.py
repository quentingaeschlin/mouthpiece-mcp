"""The five tools, as plain functions of a System (docs/api.md, Tools). The server only wraps them."""
from __future__ import annotations

from . import settings
from . import sound
from . import speech
from .errors import MouthpieceError
from .system import System

TURN_WAIT = 60
BUSY = "Another Call is still playing after 60 s; try again in a moment."
EMPTY = "There is nothing to say: `text` is empty."


def chime(why: str, system: System) -> dict:
    try:
        with system.turn(TURN_WAIT):
            system.play(sound.chime_samples(), sound.RATE)
    except TimeoutError:
        raise MouthpieceError(BUSY)
    return {"played": "chime"}


def say(text: str, why: str, system: System, client: str | None = None) -> dict:
    parts = speech.sentences(text)
    if not parts:
        raise MouthpieceError(EMPTY)
    settings_in_use = settings.read(system.config_dir, client)
    voice = settings_in_use["voice"]
    model = settings_in_use["model"]
    try:
        with system.turn(TURN_WAIT):
            speech.speak(system, parts, voice, model)
    except TimeoutError:
        raise MouthpieceError(BUSY)
    return {"played": "say", "voice": voice}


def voices(system: System, client: str | None = None) -> dict:
    found = settings.in_use(system.config_dir, client)
    reply = {"voices": list(settings.VOICES), "voice": found["voice"], "model": found["model"],
             "shared_voice": found["shared_voice"]}
    if found["source"]:
        reply["voice_set_by"] = found["source"]
    return reply


def set_voice(name: str, system: System, just_this_agent: bool = False,
              client: str | None = None) -> dict:
    if just_this_agent:
        return settings.change_own(system.config_dir, client, name)
    return settings.change(system.config_dir, "voice", name, settings.VOICES, "voice")


def set_model(name: str, system: System) -> dict:
    return settings.change(system.config_dir, "model", name, settings.MODELS, "model")
