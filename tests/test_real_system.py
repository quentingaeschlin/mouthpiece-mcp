"""The real System: folders, model files, Kokoro, miniaudio and the turn across processes.

Rows that need miniaudio, kokoro-onnx or filelock skip where they are not installed (the estate's
sandbox); GitHub's three systems run them all. Rows that load Kokoro need its files: set
MOUTHPIECE_MODEL_DIR to a folder that holds them, or they skip.
"""
from __future__ import annotations

import hashlib
import http.server
import multiprocessing
import os
import platform
import sys
import threading
import types
import time
from pathlib import Path

import pytest

from mouthpiece import system
from mouthpiece.errors import MouthpieceError

HOME = Path("/home/q")


def folders(os_name, env=None):
    config, cache = system.folders(os_name, env or {}, HOME)
    return [config.as_posix(), cache.as_posix()]


def test_linux_folders_follow_xdg_or_fall_back_to_home():
    assert folders("Linux") == ["/home/q/.config/mouthpiece", "/home/q/.cache/mouthpiece"]
    assert folders("Linux", {"XDG_CONFIG_HOME": "/x/c", "XDG_CACHE_HOME": "/x/k"}) == [
        "/x/c/mouthpiece", "/x/k/mouthpiece"]


def test_macos_folders_are_application_support_and_caches():
    assert folders("Darwin") == ["/home/q/Library/Application Support/mouthpiece",
                                 "/home/q/Library/Caches/mouthpiece"]


def test_windows_folders_are_in_the_home_folder_outside_appdata():
    env = {"APPDATA": "/w/Roaming", "LOCALAPPDATA": "/w/Local"}
    # Outside AppData: Windows gives each packaged app (Claude Desktop) its own copy of AppData, so
    # Settings kept there would not be shared with the other clients on the computer.
    assert folders("Windows", env) == ["/home/q/.mouthpiece/config", "/home/q/.mouthpiece/cache"]


def test_british_voices_speak_british_english():
    assert [system.lang_of(v) for v in ("af_heart", "am_adam", "bf_emma", "bm_george")] == [
        "en-us", "en-us", "en-gb", "en-gb"]


def test_every_model_and_the_voices_have_a_pinned_file_and_checksum():
    assert sorted(system.FILES) == ["full", "small", "voices"]
    assert all(len(sha) == 64 for _name, sha in system.FILES.values())


# The download, against a local server.

class Files(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture()
def served(tmp_path, monkeypatch):
    """A local release holding one small file, and FILES pointing at it with its checksum."""
    root = tmp_path / "release"
    root.mkdir()
    (root / "tiny.onnx").write_bytes(b"kokoro" * 1000)
    sha = hashlib.sha256((root / "tiny.onnx").read_bytes()).hexdigest()
    handler = lambda *a, **k: Files(*a, directory=str(root), **k)  # noqa: E731
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(system, "RELEASE", f"http://127.0.0.1:{server.server_port}/")
    monkeypatch.setattr(system, "FILES", {"small": ("tiny.onnx", sha)})
    yield root, tmp_path / "cache"
    server.shutdown()


def test_a_missing_file_downloads_into_the_cache(served):
    root, cache = served
    path = system.fetch("small", cache)
    assert [path.name, path.read_bytes() == (root / "tiny.onnx").read_bytes()] == ["tiny.onnx", True]


def test_a_file_already_there_is_not_downloaded_again(served):
    root, cache = served
    system.fetch("small", cache)
    (root / "tiny.onnx").unlink()
    assert system.fetch("small", cache).name == "tiny.onnx"


def test_a_damaged_download_is_refused_and_left_out(served, monkeypatch):
    _root, cache = served
    monkeypatch.setattr(system, "FILES", {"small": ("tiny.onnx", "0" * 64)})
    with pytest.raises(MouthpieceError, match="damaged"):
        system.fetch("small", cache)
    assert sorted(p.name for p in cache.iterdir()) == []


def test_a_failed_download_says_where_to_fetch_it_by_hand(served, monkeypatch):
    _root, cache = served
    monkeypatch.setattr(system, "FILES", {"small": ("absent.onnx", "0" * 64)})
    with pytest.raises(MouthpieceError) as caught:
        system.fetch("small", cache)
    assert [system.RELEASE + "absent.onnx" in str(caught.value), str(cache) in str(caught.value)] == [
        True, True]


# Sound, through miniaudio.

def test_play_lasts_as_long_as_the_sound_on_the_null_device():
    miniaudio = pytest.importorskip("miniaudio")
    if miniaudio.Backend.NULL not in miniaudio.get_enabled_backends():
        pytest.skip("miniaudio has no null backend here")
    start = time.monotonic()
    system.play([0.0] * 12000, 24000, backends=["null"])
    assert 0.4 < time.monotonic() - start < 2.0


def test_no_output_device_is_an_error_that_names_the_backends(monkeypatch):
    miniaudio = pytest.importorskip("miniaudio")

    def refuse(*args, **kwargs):
        raise miniaudio.MiniaudioError("failed to init device", -401)

    monkeypatch.setattr(miniaudio, "PlaybackDevice", refuse)
    with pytest.raises(MouthpieceError, match="No audio output device") as caught:
        system.play([0.0] * 100, 24000)
    assert "backends" in str(caught.value)


# The turn, across processes.

def hold(cache, seconds, ready):
    with system.turn_in(Path(cache))(5):
        ready.set()
        time.sleep(seconds)


def test_a_second_process_waits_for_the_turn_and_gives_up_at_its_timeout(tmp_path):
    pytest.importorskip("filelock")
    ready = multiprocessing.Event()
    other = multiprocessing.Process(target=hold, args=(str(tmp_path), 3, ready))
    other.start()
    ready.wait(10)
    try:
        with pytest.raises(TimeoutError):
            with system.turn_in(tmp_path)(0.5):
                pass
    finally:
        other.join()
    with system.turn_in(tmp_path)(1):
        assert True


# Kokoro, on its real files.

MODELS = os.environ.get("MOUTHPIECE_MODEL_DIR")
APPLE_SILICON = platform.system() == "Darwin" and platform.machine() == "arm64"
SMALL_SILENT = ("The small model produced no sound on this computer. Ask your agent to switch to the "
                "full model.")
FULL_SILENT = ("The full model produced no sound on this computer. Run `uvx mouthpiece-mcp --check` "
               "and open an issue on Mouthpiece's GitHub page with its output.")
needs_models = pytest.mark.skipif(not MODELS, reason="MOUTHPIECE_MODEL_DIR not set")


@needs_models
@pytest.mark.parametrize("model", ["small", "full"])
def test_kokoro_renders_a_sentence_in_each_model(model):
    pytest.importorskip("kokoro_onnx")
    if model == "small" and APPLE_SILICON:
        # The int8 model renders nothing on Apple Silicon (CI, 21 Dec): Mouthpiece says so plainly.
        with pytest.raises(MouthpieceError) as caught:
            system.Renderer(Path(MODELS))("Mouthpiece is working.", "af_heart", model)
        assert str(caught.value) == SMALL_SILENT
        return
    samples, rate = system.Renderer(Path(MODELS))("Mouthpiece is working.", "af_heart", model)
    assert [rate, len(samples) > rate // 2, float(max(abs(s) for s in samples)) > 0.05] == [
        24000, True, True]


@needs_models
def test_kokoro_speaks_british_english_for_a_british_voice():
    pytest.importorskip("kokoro_onnx")
    samples, rate = system.Renderer(Path(MODELS))("Good evening.", "bf_emma", "full")
    assert rate == 24000 and len(samples) > 0


# The first run: the download says what it fetches, and the server fetches before the first Say.

def test_a_download_says_what_it_fetches_and_how_big(served, capsys):
    _root, cache = served
    system.fetch("small", cache)
    assert capsys.readouterr().err.splitlines()[0] == "Mouthpiece: downloading tiny.onnx (0 MB), once…"


def test_a_file_already_there_is_fetched_silently(served, capsys):
    _root, cache = served
    system.fetch("small", cache)
    capsys.readouterr()
    system.fetch("small", cache)
    assert capsys.readouterr().err == ""


def test_the_server_prefetches_the_model_in_use_and_the_voices(tmp_path, monkeypatch):
    fetched = []
    monkeypatch.setattr(system, "fetch", lambda name, cache: fetched.append(name))
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "settings.json").write_text('{"model": "small"}')
    system.prefetch(tmp_path / "config", tmp_path / "cache")
    assert fetched == ["small", "voices"]


def test_a_failed_prefetch_is_left_for_the_first_say(tmp_path, monkeypatch):
    def refuse(name, cache):
        raise MouthpieceError("offline")

    monkeypatch.setattr(system, "fetch", refuse)
    assert system.prefetch(tmp_path / "config", tmp_path / "cache") is None


# A render that fails or comes back empty, with a stand-in Kokoro.

def rendered_by(tmp_path, monkeypatch, create, model):
    class Stand:
        def __init__(self, *files):
            pass

        def create(self, *args, **kwargs):
            return create()

    monkeypatch.setitem(sys.modules, "kokoro_onnx", types.SimpleNamespace(Kokoro=Stand))
    monkeypatch.setattr(system, "fetch", lambda name, cache: tmp_path / name)
    try:
        return system.Renderer(tmp_path)("Hello.", "af_heart", model)
    except MouthpieceError as exc:
        return str(exc)


def crash():
    raise ValueError("zero-size array to reduction operation maximum which has no identity")


def test_a_render_that_crashes_is_a_plain_error(tmp_path, monkeypatch):
    assert rendered_by(tmp_path, monkeypatch, crash, "small") == SMALL_SILENT


def test_an_empty_render_is_a_plain_error(tmp_path, monkeypatch):
    assert rendered_by(tmp_path, monkeypatch, lambda: ([], 24000), "full") == FULL_SILENT


def test_a_render_with_sound_is_returned_as_is(tmp_path, monkeypatch):
    assert rendered_by(tmp_path, monkeypatch, lambda: ([0.1, 0.2], 24000), "full") == ([0.1, 0.2], 24000)
