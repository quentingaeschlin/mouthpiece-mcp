"""Slice 2: the Chime, a generated tone that waits its turn (docs/api.md)."""
from __future__ import annotations

import tempfile

from mouthpiece import tools
from mouthpiece.errors import MouthpieceError
from tests.fakes import FakeComputer

BUSY = "Another Call is still playing after 60 s; try again in a moment."


def fake(busy=False):
    return FakeComputer(tempfile.mkdtemp(), busy=busy)


def chimed(busy=False):
    computer = fake(busy)
    try:
        tools.chime("done", computer.system())
    except MouthpieceError:
        pass
    return computer


def refusal(busy):
    try:
        tools.chime("done", fake(busy).system())
    except MouthpieceError as exc:
        return str(exc)
    return None


def samples():
    return chimed().played[0][0]


def peak():
    return round(max(abs(x) for x in samples()), 2)


def ends():
    found = samples()
    return [found[0], found[-1]]


def crossings():
    found = samples()
    return sum(1 for a, b in zip(found, found[1:]) if (a < 0) != (b < 0))


def test_chime_returns_played():
    assert tools.chime("done", fake().system()) == {"played": "chime"}


def test_chime_plays_once():
    assert len(chimed().played) == 1


def test_chime_plays_at_24000_hz():
    assert [rate for _, rate in chimed().played] == [24000]


def test_chime_lasts_a_quarter_second():
    assert len(samples()) == 6000


def test_chime_peaks_at_half_scale():
    assert peak() == 0.5


def test_chime_fades_in_and_out():
    assert ends() == [0.0, 0.0]


def test_chime_is_an_880_hz_tone():
    assert crossings() == 440


def test_chime_waits_60_s_for_its_turn():
    assert chimed().waited == [60]


def test_chime_while_another_plays_is_an_error_and_plays_nothing():
    assert [refusal(True), chimed(True).played] == [BUSY, []]
