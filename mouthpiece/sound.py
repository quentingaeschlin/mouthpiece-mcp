"""The tones Mouthpiece generates (docs/api.md): pure Python samples, no numpy."""
from __future__ import annotations

import math

RATE = 24000
CHIME_HZ = 880
CHIME_SECONDS = 0.25
CHIME_PEAK = 0.5
FADE_SECONDS = 0.01


def chime_samples() -> list:
    count = int(RATE * CHIME_SECONDS)
    fade = int(RATE * FADE_SECONDS)
    return [
        CHIME_PEAK * (min(i, count - 1 - i, fade) / fade)
        * math.sin(2 * math.pi * CHIME_HZ * i / RATE)
        for i in range(count)
    ]
