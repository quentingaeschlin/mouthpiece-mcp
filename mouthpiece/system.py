"""The seams between Mouthpiece and the computer: sound, speech, the turn lock and the folders.

Tools reach the computer only through a `System`. Tests pass a fake one (tests/fakes.py); the
real one imports miniaudio, kokoro-onnx and filelock only when a Call needs them.
"""
from __future__ import annotations

import hashlib
import os
import platform
import sys
import threading
import urllib.request
from array import array
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from .errors import MouthpieceError

Samples = Sequence[float]
"""Mono samples between -1.0 and 1.0."""

APP = "mouthpiece"
# kokoro-onnx's own release of the Kokoro-82M files (Apache 2.0), fetched on first use, never shipped.
RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
FILES = {
    "full": ("kokoro-v1.0.onnx", "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a"),
    "small": ("kokoro-v1.0.int8.onnx", "ae315a79b623f244700e4afb9246c46a26066782e049ba174bf3ba433970ee9c"),
    "voices": ("voices-v1.0.bin", "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}
CHUNK = 1 << 20
# What a Say tells the agent when Kokoro renders nothing (the int8 model on Apple Silicon does).
SILENT = {
    "small": "The small model produced no sound on this computer. Ask your agent to switch to the "
             "full model.",
    "full": "The {model} model produced no sound on this computer. Run `uvx mouthpiece-mcp --check` "
            "and open an issue on Mouthpiece's GitHub page with its output.",
}
FETCHING = threading.Lock()
DRAIN_SECONDS = 0.3


@dataclass
class System:
    play: Callable[[Samples, int], None]
    """play(samples, rate): plays them through the default output; returns once they have played."""

    render: Callable[[str, str, str], tuple[Samples, int]]
    """render(sentence, voice, model): the sentence as samples and their rate."""

    turn: Callable[[float], AbstractContextManager]
    """turn(timeout): held while a Call plays; TimeoutError when another Call holds it past timeout."""

    config_dir: Path
    """Where the Settings file lives."""

    cache_dir: Path
    """Where the Model files and the turn lock live."""


def folders(os_name: str, env: dict, home: Path) -> tuple[Path, Path]:
    """(config folder, cache folder) on `os_name`, as platform.system() names it."""
    if os_name == "Windows":
        # Not AppData: Windows gives each packaged app (Claude Desktop) a private copy of it, so a
        # Voice chosen there would not reach the other clients, and the Model would download twice.
        return home / f".{APP}" / "config", home / f".{APP}" / "cache"
    if os_name == "Darwin":
        return home / "Library" / "Application Support" / APP, home / "Library" / "Caches" / APP
    config = Path(env.get("XDG_CONFIG_HOME") or home / ".config")
    cache = Path(env.get("XDG_CACHE_HOME") or home / ".cache")
    return config / APP, cache / APP


def lang_of(voice: str) -> str:
    """The English Kokoro speaks a voice in: British for the b* voices, American otherwise."""
    return "en-gb" if voice.startswith("b") else "en-us"


def fetch(name: str, cache_dir: Path) -> Path:
    """The file for `name` (a Model, or "voices") in `cache_dir`, downloaded and checked if missing."""
    filename, sha = FILES[name]
    path = Path(cache_dir) / filename
    with FETCHING:
        return path if path.exists() else _download(filename, sha, path, cache_dir)


def _download(filename: str, sha: str, path: Path, cache_dir: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    url = RELEASE + filename
    # One .part per process, so two clients fetching at once never write the same file.
    part = path.with_name(f"{filename}.{os.getpid()}.part")
    digest = hashlib.sha256()
    try:
        with urllib.request.urlopen(url, timeout=60) as reply, open(part, "wb") as out:
            size = int(reply.headers.get("Content-Length") or 0)
            print(f"Mouthpiece: downloading {filename} ({size // 1_000_000} MB), once…", file=sys.stderr,
                  flush=True)
            while block := reply.read(CHUNK):
                digest.update(block)
                out.write(block)
    except OSError as exc:
        part.unlink(missing_ok=True)
        raise MouthpieceError(f"Could not download {filename}: {exc}. Fetch {url} into {cache_dir} "
                              "by hand; the next Say tries again.") from None
    if digest.hexdigest() != sha:
        part.unlink(missing_ok=True)
        raise MouthpieceError(f"{filename} downloaded damaged (its checksum does not match); "
                              "the next Say downloads it again.")
    part.replace(path)
    return path


def prefetch(config_dir: Path, cache_dir: Path) -> None:
    """Fetch the Model in use and the voices before the first Say needs them; a failure is left for
    that Say, which tries again and reports it."""
    from .settings import read

    try:
        for name in (read(Path(config_dir))["model"], "voices"):
            fetch(name, cache_dir)
    except MouthpieceError:
        return None
    return None


class Renderer:
    """render(sentence, voice, model) with Kokoro, each Model loaded once, its files fetched on first use."""

    def __init__(self, cache_dir: Path):
        self.cache_dir, self.loaded, self.lock = Path(cache_dir), {}, threading.Lock()

    def __call__(self, sentence: str, voice: str, model: str):
        with self.lock:
            if model not in self.loaded:
                from kokoro_onnx import Kokoro
                self.loaded[model] = Kokoro(str(fetch(model, self.cache_dir)),
                                            str(fetch("voices", self.cache_dir)))
            kokoro = self.loaded[model]
        try:
            samples, rate = kokoro.create(sentence, voice=voice, lang=lang_of(voice))
        except Exception:
            samples, rate = [], 0
        if len(samples) == 0:
            raise MouthpieceError(SILENT.get(model, SILENT["full"]).format(model=model))
        return samples, rate


def play(samples: Samples, rate: int, backends=None) -> None:
    """Play mono float samples through the default output, returning once they have played."""
    import miniaudio

    data = array("f", samples.astype("float32").tobytes()) if hasattr(samples, "astype") else array("f", samples)
    done = threading.Event()

    def feed():
        frames = yield array("f")
        at = 0
        while at < len(data):
            chunk = data[at:at + frames]
            at += frames
            frames = yield chunk
        done.set()
        while True:
            frames = yield array("f", bytes(4 * frames))

    chosen = [getattr(miniaudio.Backend, b.upper()) for b in backends] if backends else None
    try:
        device = miniaudio.PlaybackDevice(output_format=miniaudio.SampleFormat.FLOAT32, nchannels=1,
                                          sample_rate=rate, backends=chosen)
    except miniaudio.MiniaudioError as exc:
        names = sorted(b.name.lower() for b in miniaudio.get_enabled_backends())
        raise MouthpieceError(f"No audio output device: {exc}. Audio backends here: "
                              f"{', '.join(names)}.") from None
    stream = feed()
    next(stream)
    try:
        device.start(stream)
        done.wait(len(data) / rate + 10)
        threading.Event().wait(DRAIN_SECONDS)
    finally:
        device.close()


def turn_in(cache_dir: Path):
    """turn(timeout) over one lock file in `cache_dir`, shared by every Mouthpiece on the computer."""
    @contextmanager
    def turn(timeout: float):
        import filelock

        Path(cache_dir).mkdir(parents=True, exist_ok=True)
        lock = filelock.FileLock(str(Path(cache_dir) / "turn.lock"))
        try:
            lock.acquire(timeout=timeout)
        except filelock.Timeout:
            raise TimeoutError("another Call holds the turn") from None
        try:
            yield
        finally:
            lock.release()

    return turn


def real_system() -> System:
    """The System on this computer."""
    config_dir, cache_dir = folders(platform.system(), dict(os.environ), Path.home())
    return System(play=play, render=Renderer(cache_dir), turn=turn_in(cache_dir),
                  config_dir=config_dir, cache_dir=cache_dir)
