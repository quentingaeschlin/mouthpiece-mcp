"""The two Settings, Voice and Model, kept in one JSON file every client shares (docs/api.md)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .errors import MouthpieceError

VOICES = ("af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", "af_kore", "af_nicole",
          "af_nova", "af_river", "af_sarah", "af_sky", "am_adam", "am_echo", "am_eric",
          "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck", "am_santa", "bf_alice",
          "bf_emma", "bf_isabella", "bf_lily", "bm_daniel", "bm_fable", "bm_george", "bm_lewis")
MODELS = ("full", "small")
DEFAULTS = {"voice": "af_heart", "model": "full"}
FILE = "settings.json"
OWN_VOICE = "MOUTHPIECE_VOICE"
"""A client's own Voice, set in its MCP config; it wins over the shared Voice for that client."""


SHARED = "shared"
"""The name that gives an agent the shared Voice again, in place of its own."""
NO_NAME = ("This client does not give its name, so it cannot have a voice of its own here. Set "
           "MOUTHPIECE_VOICE in its MCP configuration instead.")
SET_BY_AGENT = "set_voice for this agent"


def stored(config_dir: Path) -> dict:
    """The file: the shared Voice and Model (DEFAULTS for any missing) and each agent's own Voice,
    by client name; DEFAULTS and none when the file is missing or broken."""
    settings = {**DEFAULTS, "own": {}}
    try:
        found = json.loads((config_dir / FILE).read_text())
    except (OSError, ValueError):
        return settings
    if not isinstance(found, dict):
        return settings
    for key in DEFAULTS:
        if key in found:
            settings[key] = found[key]
    own = found.get("own")
    if isinstance(own, dict):
        settings["own"] = {k: v for k, v in own.items() if isinstance(k, str) and v in VOICES}
    return settings


def own_voice() -> str | None:
    """This client's own Voice from MOUTHPIECE_VOICE, or None; an unknown name is an error."""
    voice = os.environ.get(OWN_VOICE)
    if voice and voice not in VOICES:
        raise MouthpieceError(f"{OWN_VOICE} is '{voice}', which is not a voice. Valid voices: "
                              f"{', '.join(VOICES)}.")
    return voice or None


def in_use(config_dir: Path, client: str | None = None) -> dict:
    """What `client` uses: its voice, the model, the shared voice, and what set its voice (None
    when it is the shared one). MOUTHPIECE_VOICE wins, then the agent's own, then the shared."""
    found = stored(config_dir)
    voice, source = found["voice"], None
    if client and client in found["own"]:
        voice, source = found["own"][client], SET_BY_AGENT
    env = own_voice()
    if env:
        voice, source = env, OWN_VOICE
    return {"voice": voice, "model": found["model"], "shared_voice": found["voice"], "source": source}


def read(config_dir: Path, client: str | None = None) -> dict:
    """The Voice and Model in use by `client`."""
    found = in_use(config_dir, client)
    return {"voice": found["voice"], "model": found["model"]}


def _write(config_dir: Path, settings: dict) -> None:
    """The file, with own voices only when an agent has one."""
    kept = {key: value for key, value in settings.items() if key != "own" or value}
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / FILE).write_text(json.dumps(kept))


def change(config_dir: Path, key: str, value: str, valid, label: str) -> dict:
    """Set one shared setting for every client, or raise naming the valid ones and write nothing."""
    if value not in valid:
        raise MouthpieceError(f"Unknown {label} '{value}'. Valid {label}s: {', '.join(valid)}.")
    settings = stored(config_dir)
    settings[key] = value
    _write(config_dir, settings)
    return {key: value}


def change_own(config_dir: Path, client: str | None, value: str) -> dict:
    """Give `client` a voice of its own, or the shared one again with SHARED."""
    if not client:
        raise MouthpieceError(NO_NAME)
    if value != SHARED and value not in VOICES:
        raise MouthpieceError(f"Unknown voice '{value}'. Valid voices: {', '.join(VOICES)}.")
    settings = stored(config_dir)
    if value == SHARED:
        settings["own"].pop(client, None)
    else:
        settings["own"][client] = value
    _write(config_dir, settings)
    return {"voice": settings["own"].get(client, settings["voice"]), "for": client}
