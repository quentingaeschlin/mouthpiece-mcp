"""The two Settings, Voice and Model, kept in one JSON file every client shares (docs/api.md)."""
from __future__ import annotations

import json
from pathlib import Path

from .errors import MouthpieceError

VOICES = ("af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", "af_kore", "af_nicole",
          "af_nova", "af_river", "af_sarah", "af_sky", "am_adam", "am_echo", "am_eric",
          "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck", "am_santa", "bf_alice",
          "bf_emma", "bf_isabella", "bf_lily", "bm_daniel", "bm_fable", "bm_george", "bm_lewis")
MODELS = ("full", "small")
DEFAULTS = {"voice": "af_heart", "model": "full"}
FILE = "settings.json"


def read(config_dir: Path) -> dict:
    """The settings in use: DEFAULTS, each key overridden by the file, or DEFAULTS if it is missing or broken."""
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


def change(config_dir: Path, key: str, value: str, valid, label: str) -> dict:
    """Set one setting for every client, or raise naming the valid ones and write nothing."""
    if value not in valid:
        raise MouthpieceError(f"Unknown {label} '{value}'. Valid {label}s: {', '.join(valid)}.")
    settings = read(config_dir)
    settings[key] = value
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / FILE).write_text(json.dumps(settings))
    return {key: value}
