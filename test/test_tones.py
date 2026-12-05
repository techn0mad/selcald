# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
import math

import pytest

from selcald.tones import DEFAULT_ALPHABET, SELCAL16, SELCAL32, Tone, alphabet

# ICAO Annex 10, Vol. III, Part II, Table 3-1 (Amendment 91): designator -> Hz,
# in the table's order. The first 16 are the original (ARINC 714) tones.
ORIGINAL = {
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
SELCAL32_ADDED = {
    "T": 329.2,
    "U": 365.2,
    "V": 405.0,
    "W": 449.3,
    "X": 498.3,
    "Y": 552.7,
    "Z": 613.1,
    "1": 680.0,
    "2": 754.2,
    "3": 836.6,
    "4": 927.9,
    "5": 1029.2,
    "6": 1141.6,
    "7": 1266.2,
    "8": 1404.4,
    "9": 1557.8,
}


# --- alphabets ------------------------------------------------------------------


def test_selcal16_is_the_original_sixteen_in_designator_order() -> None:
    assert [t.designator for t in SELCAL16] == list(ORIGINAL)
    assert [t.frequency for t in SELCAL16] == list(ORIGINAL.values())


def test_selcal32_is_annex10_table_3_1_in_order() -> None:
    expected = {**ORIGINAL, **SELCAL32_ADDED}
    assert [t.designator for t in SELCAL32] == list(expected)
    assert [t.frequency for t in SELCAL32] == list(expected.values())
    assert SELCAL32[:16] == SELCAL16


def test_tone_iterates_all_32_in_designator_order() -> None:
    assert tuple(Tone) == SELCAL32


def test_default_alphabet_is_selcal16() -> None:
    # The cautious default: 16 tones tolerate more frequency error.
    assert DEFAULT_ALPHABET is SELCAL16


@pytest.mark.parametrize("size, expected", [(16, SELCAL16), (32, SELCAL32)])
def test_alphabet_by_size(size: int, expected: tuple[Tone, ...]) -> None:
    assert alphabet(size) is expected


def test_alphabet_rejects_other_sizes() -> None:
    with pytest.raises(ValueError, match="16 or 32"):
        alphabet(12)


@pytest.mark.parametrize("tones, step", [(SELCAL16, 0.045), (SELCAL32, 0.0225)])
def test_tones_are_log_spaced(tones: tuple[Tone, ...], step: float) -> None:
    # Annex 10: "spaced by Log-1 0.045" (16 tones), "Log-1 0.0225" (32 tones).
    freqs = sorted(t.frequency for t in tones)
    for lo, hi in zip(freqs, freqs[1:], strict=False):
        assert math.log10(hi / lo) == pytest.approx(step, abs=0.0005)


def test_new_tones_sit_halfway_between_original_ones() -> None:
    order = "ATBUCVDWEXFYGZH1J2K3L4M5P6Q7R8S9"
    assert "".join(t.designator for t in sorted(SELCAL32, key=lambda t: t.frequency)) == order


# --- designators and names -------------------------------------------------------


@pytest.mark.parametrize("digit", "123456789")
def test_numeric_designators(digit: str) -> None:
    tone = Tone.lookup(digit)
    assert tone.designator == digit
    assert str(tone) == digit
    assert tone.name == f"N{digit}"  # enum member names can't start with a digit


def test_letter_is_an_alias_for_designator() -> None:
    assert Tone.J.letter == "J"
    assert Tone.N5.letter == "5"


@pytest.mark.parametrize(
    "tone, phonetic",
    [
        (Tone.A, "Alfa"),
        (Tone.J, "Juliett"),
        (Tone.S, "Sierra"),
        (Tone.T, "Tango"),
        (Tone.X, "X-ray"),
        (Tone.Z, "Zulu"),
        (Tone.N1, "One"),
        (Tone.N9, "Nine"),
    ],
)
def test_icao_phonetic_names(tone: Tone, phonetic: str) -> None:
    assert tone.phonetic == phonetic


@pytest.mark.parametrize("text", ["J", "j", "Juliett", "JULIETT", "juliet", "Juliette", " J "])
def test_lookup_accepts_designator_icao_name_and_common_spellings(text: str) -> None:
    assert Tone.lookup(text) is Tone.J


@pytest.mark.parametrize(
    "text, tone",
    [
        ("Alpha", Tone.A),
        ("alfa", Tone.A),
        ("xray", Tone.X),
        ("X-RAY", Tone.X),
        ("Tree", Tone.N3),
        ("fower", Tone.N4),
        ("Fife", Tone.N5),
        ("Niner", Tone.N9),
        ("nine", Tone.N9),
    ],
)
def test_lookup_aliases(text: str, tone: Tone) -> None:
    assert Tone.lookup(text) is tone


@pytest.mark.parametrize("text", ["I", "N", "O", "0", "Foobar", "", "N1"])
def test_lookup_rejects_unknown(text: str) -> None:
    # I, N, O and 0 are not SELCAL designators; "N1" is only an internal name.
    with pytest.raises(ValueError):
        Tone.lookup(text)


@pytest.mark.parametrize("text", ["T", "Tango", "9", "niner"])
def test_lookup_in_selcal16_rejects_selcal32_tones(text: str) -> None:
    with pytest.raises(ValueError, match="16-tone"):
        Tone.lookup(text, alphabet=SELCAL16)


# --- nearest ----------------------------------------------------------------------


@pytest.mark.parametrize("tone", list(SELCAL32))
def test_nearest_exact_frequency(tone: Tone) -> None:
    assert Tone.nearest(tone.frequency, alphabet=SELCAL32) is tone


@pytest.mark.parametrize("tone", list(SELCAL16))
def test_nearest_defaults_to_selcal16(tone: Tone) -> None:
    assert Tone.nearest(tone.frequency) is tone
    assert Tone.nearest(Tone.T.frequency) is None  # 5.3 % from A and B


def test_nearest_within_default_tolerance() -> None:
    assert Tone.nearest(714.7) is Tone.J  # 0.2 % low
    assert Tone.nearest(716.1 * 1.019) is Tone.J


def test_nearest_outside_tolerance_is_none() -> None:
    assert Tone.nearest(100.0) is None
    assert Tone.nearest(340.0, alphabet=SELCAL32) is Tone.B  # 3.3 % above T, 1.9 % below B
    assert Tone.nearest(337.0, alphabet=SELCAL32) is None  # 2.4 % / 2.8 %


def test_nearest_picks_closest_not_first_match() -> None:
    # 330 Hz: 5.6 % above A, 0.2 % above T, 4.8 % below B.
    assert Tone.nearest(330.0, tolerance=0.1, alphabet=SELCAL32) is Tone.T
    assert Tone.nearest(330.0, tolerance=0.1) is Tone.B


def test_nearest_respects_the_alphabet() -> None:
    assert Tone.nearest(500.0, alphabet=SELCAL32) is Tone.X  # 0.3 % above X
    assert Tone.nearest(500.0) is None  # 16 tones: E +5.7 %, F -4.7 %
    assert Tone.nearest(500.0, tolerance=0.05) is Tone.F


def test_nearest_custom_tolerance() -> None:
    assert Tone.nearest(716.1 * 1.03) is None
    assert Tone.nearest(716.1 * 1.03, tolerance=0.04) is Tone.J
    assert Tone.nearest(716.1 * 1.03, tolerance=0.04, alphabet=SELCAL32) is Tone.N2


def test_lookup_rejects_non_ascii_look_alikes() -> None:
    with pytest.raises(ValueError):
        Tone.lookup("ſ")  # upper-cases to "S"


def test_nearest_with_an_empty_alphabet_is_a_clear_error() -> None:
    with pytest.raises(ValueError, match="empty"):
        Tone.nearest(312.6, alphabet=())
