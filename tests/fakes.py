"""A System that records what would have played, for every test (mouthpiece/system.py)."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path

from mouthpiece.system import System


class FakeComputer:
    """What Calls did: `events` in order, `played` (samples, rate), `rendered` (sentence, voice, model)."""

    def __init__(self, folder, busy=False):
        self.folder = Path(folder)
        self.busy = busy
        self.played = []
        self.rendered = []
        self.events = []
        self.waited = []

    def play(self, samples, rate):
        self.events.append(("play", len(samples)))
        self.played.append((list(samples), rate))

    def render(self, sentence, voice, model):
        self.events.append(("render", sentence))
        self.rendered.append((sentence, voice, model))
        return [0.0] * (len(sentence) * 10), 24000

    @contextmanager
    def turn(self, timeout):
        self.waited.append(timeout)
        if self.busy:
            raise TimeoutError("another Call holds the turn")
        yield

    def system(self) -> System:
        return System(play=self.play, render=self.render, turn=self.turn,
                      config_dir=self.folder / "config", cache_dir=self.folder / "cache")
