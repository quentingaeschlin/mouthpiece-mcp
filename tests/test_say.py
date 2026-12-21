"""Slice 3: Say, the text spoken in the Voice and Model, sentence by sentence, each played while the next renders."""
from __future__ import annotations

import tempfile

from mouthpiece import tools
from mouthpiece.errors import MouthpieceError
from tests.fakes import FakeComputer

THREE = "One two. Three four! Five six?"
BUSY = "Another Call is still playing after 60 s; try again in a moment."
EMPTY = "There is nothing to say: `text` is empty."


def fake(busy=False):
    return FakeComputer(tempfile.mkdtemp(), busy=busy)


def said(text=THREE, busy=False, voice=None, model=None):
    computer = fake(busy)
    system = computer.system()
    if voice:
        tools.set_voice(voice, system)
    if model:
        tools.set_model(model, system)
    try:
        tools.say(text, "done", system)
    except MouthpieceError as exc:
        computer.error = str(exc)
    return computer


def sentences(text=THREE):
    return [sentence for sentence, _, _ in said(text).rendered]


def refused_busy():
    computer = said(busy=True)
    return [computer.error, computer.played]


def refused_empty():
    computer = said("   ")
    return [computer.error, computer.rendered]


def first_play_against_last_render():
    events = said().events
    return "before" if events.index(("play", 80)) < events.index(("render", "Five six?")) else "after"


def test_say_returns_played_in_the_voice():
    assert (tools.say("Hello there.", "done", fake().system())) == {"played": "say", "voice": "af_heart"}


def test_say_renders_in_the_chosen_voice_and_model():
    assert ([(v, m) for _, v, m in said("Hi.", voice="bf_emma", model="small").rendered]) == [("bf_emma", "small")]


def test_say_renders_sentence_by_sentence():
    assert (sentences()) == ["One two.", "Three four!", "Five six?"]


def test_a_text_without_an_end_mark_is_one_sentence():
    assert (sentences("Done for today")) == ["Done for today"]


def test_say_plays_every_sentence_in_order():
    assert ([len(samples) for samples, _ in said().played]) == [80, 110, 90]


def test_the_first_sentence_plays_before_the_last_renders():
    assert (first_play_against_last_render()) == "before"


def test_a_long_text_is_spoken_whole():
    assert (len(said("It is done. " * 40).played)) == 40


def test_say_waits_60_s_for_its_turn():
    assert (said().waited) == [60]


def test_say_while_another_plays_is_an_error_and_plays_nothing():
    assert (refused_busy()) == [BUSY, []]


def test_an_empty_text_is_an_error_and_renders_nothing():
    assert (refused_empty()) == [EMPTY, []]
