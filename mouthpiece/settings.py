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


def stored(config_dir: Path) -> dict:
    """The shared settings: DEFAULTS, each key overridden by the file, or DEFAULTS if it is missing or broken."""
    try:
        found = json.loads((config_dir / FILE).read_text())
    except (OSError, ValueError):
        return dict(DEFAULTS)
    if not isinstance(found, dict):
        return dict(DEFAULTS)
    settings = dict(DEFAULTS)
    for key in DEFAULTS:
        if key in found:
            settings[key] = found[key]
    return settings


def own_voice() -> str | None:
    """This client's own Voice from MOUTHPIECE_VOICE, or None; an unknown name is an error."""
    voice = os.environ.get(OWN_VOICE)
    if voice and voice not in VOICES:
        raise MouthpieceError(f"{OWN_VOICE} is '{voice}', which is not a voice. Valid voices: "
                              f"{', '.join(VOICES)}.")
    return voice or None


def read(config_dir: Path) -> dict:
    """The settings in use by this client: the shared ones, with its own Voice if it has one."""
    settings = stored(config_dir)
    voice = own_voice()
    if voice:
        settings["voice"] = voice
    return settings


def change(config_dir: Path, key: str, value: str, valid, label: str) -> dict:
    """Set one setting for every client, or raise naming the valid ones and write nothing."""
    if value not in valid:
        raise MouthpieceError(f"Unknown {label} '{value}'. Valid {label}s: {', '.join(valid)}.")
    settings = stored(config_dir)
    settings[key] = value
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / FILE).write_text(json.dumps(settings))
    return {key: value}
