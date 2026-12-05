# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
import pytest

from selcald.tones import Tone

# ARINC 714 / ICAO Annex 10 SELCAL tone frequencies (Hz), in designator order.
EXPECTED = {
    "A": 312.6,
    "B": 346.7,
    "C": 384.6,
    "D": 426.6,
    "E": 473.2,
    "F": 524.8,
    "G": 582.1,
    "H": 645.7,
    "J": 716.1,
    "K": 794.3,
    "L": 881.0,
    "M": 977.2,
    "P": 1083.9,
    "Q": 1202.3,
    "R": 1333.5,
    "S": 1479.1,
}


def test_sixteen_tones_in_designator_order() -> None:
    assert [t.letter for t in Tone] == list(EXPECTED)
    assert [t.frequency for t in Tone] == list(EXPECTED.values())


def test_frequencies_ascend() -> None:
    freqs = [t.frequency for t in Tone]
    assert freqs == sorted(freqs)


@pytest.mark.parametrize(
    "tone, phonetic",
    [(Tone.A, "Alfa"), (Tone.J, "Juliett"), (Tone.S, "Sierra"), (Tone.Q, "Quebec")],
)
def test_icao_phonetic_names(tone: Tone, phonetic: str) -> None:
    assert tone.phonetic == phonetic


@pytest.mark.parametrize("text", ["J", "j", "Juliett", "JULIETT", "juliet", "Juliette", " J "])
def test_lookup_accepts_letter_icao_name_and_common_spellings(text: str) -> None:
    assert Tone.lookup(text) is Tone.J


@pytest.mark.parametrize("text", ["Alpha", "alfa", "a"])
def test_lookup_alpha_alias(text: str) -> None:
    assert Tone.lookup(text) is Tone.A


@pytest.mark.parametrize("text", ["I", "N", "O", "T", "Foobar", ""])
def test_lookup_rejects_unknown(text: str) -> None:
    # I, N and O are not 16-tone SELCAL designators; T is past S.
    with pytest.raises(ValueError):
        Tone.lookup(text)


@pytest.mark.parametrize("tone", list(Tone))
def test_nearest_exact_frequency(tone: Tone) -> None:
    assert Tone.nearest(tone.frequency) is tone


def test_nearest_within_default_tolerance() -> None:
    assert Tone.nearest(714.7) is Tone.J  # 0.2 % low
    assert Tone.nearest(716.1 * 1.019) is Tone.J


def test_nearest_outside_tolerance_is_none() -> None:
    assert Tone.nearest(500.0) is None  # between E (+5.7 %) and F (-4.7 %)
    assert Tone.nearest(500.0, tolerance=0.05) is Tone.F
    assert Tone.nearest(100.0) is None


def test_nearest_picks_closest_not_first_match() -> None:
    # 330 Hz is 5.6 % above A but only 4.8 % below B.
    assert Tone.nearest(330.0, tolerance=0.1) is Tone.B


def test_nearest_custom_tolerance() -> None:
    assert Tone.nearest(716.1 * 1.03) is None
    assert Tone.nearest(716.1 * 1.03, tolerance=0.04) is Tone.J


def test_str_is_letter() -> None:
    assert str(Tone.P) == "P"
