"""Cutting text into sentences and speaking them one by one, each played while the next renders."""
from __future__ import annotations

import re
import threading

from .system import System

BREAK = re.compile(r"(?<=[.!?])\s+")


def sentences(text: str) -> list[str]:
    """The sentences of `text`, each stripped, empty ones dropped."""
    return [part for part in (piece.strip() for piece in BREAK.split(text.strip())) if part]


def speak(system: System, parts: list[str], voice: str, model: str) -> None:
    """Render and play `parts` in order, rendering the next while the current plays."""
    current = system.render(parts[0], voice, model)
    for index, part in enumerate(parts):
        outcome: dict[str, object] = {}

        def render_next() -> None:
            if index + 1 < len(parts):
                outcome["next"] = system.render(parts[index + 1], voice, model)

        thread = threading.Thread(target=render_next)
        thread.start()
        system.play(*current)
        thread.join()
        current = outcome.get("next", current)
