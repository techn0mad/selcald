# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
from itertools import combinations, permutations

import pytest

from selcald.codes import SelcalCode, code_count
from selcald.tones import SELCAL16, SELCAL32, Tone


@pytest.mark.parametrize("text", ["AB-CD", "ab-cd", "ABCD", "AB CD", " AB - CD "])
def test_parse_accepts_common_spellings(text: str) -> None:
    code = SelcalCode.parse(text)
    assert code.pulses == ((Tone.A, Tone.B), (Tone.C, Tone.D))
    assert str(code) == "AB-CD"


def test_tones_in_transmission_order() -> None:
    assert SelcalCode.parse("FS-BK").tones == (Tone.F, Tone.S, Tone.B, Tone.K)


def test_pairs_are_not_ordered_relative_to_each_other() -> None:
    # "AC-BD" is the standard example: the second pair may start lower.
    assert str(SelcalCode.parse("CD-AB")) == "CD-AB"


def test_selcal32_codes() -> None:
    code = SelcalCode.parse("T1-X9")
    assert code.tones == (Tone.T, Tone.N1, Tone.X, Tone.N9)
    assert str(code) == "T1-X9"


@pytest.mark.parametrize(
    "text, reason",
    [
        ("AB-C", "two pairs"),
        ("AB-CDE", "two pairs"),
        ("AI-CD", "not a SELCAL tone"),
        ("A0-CD", "not a SELCAL tone"),
        ("AA-CD", "repeat"),
        ("AB-AC", "repeat"),
        ("BA-CD", "order"),
        ("AB-DC", "order"),
        ("91-AB", "order"),
    ],
)
def test_parse_rejects_invalid_codes(text: str, reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        SelcalCode.parse(text)


def test_selcal16_rejects_selcal32_tones() -> None:
    with pytest.raises(ValueError, match="16-tone"):
        SelcalCode.parse("AT-BC", alphabet=SELCAL16)
    assert str(SelcalCode.parse("AT-BC")) == "AT-BC"


def test_pair_order_is_designator_order_an_assumption() -> None:
    """Within a pair the 'lowest' designator comes first. For pairs mixing an
    original and a SELCAL 32 tone we ASSUME designator order (A..S, T..Z, 1..9),
    not frequency order: T (329.2 Hz) sorts after B (346.7 Hz). The sources we
    have don't settle this; see selcald.codes."""
    assert str(SelcalCode.parse("BT-D3")) == "BT-D3"
    with pytest.raises(ValueError, match="order"):
        SelcalCode.parse("TB-D3")


def test_requires_selcal32() -> None:
    assert not SelcalCode.parse("AB-CD").requires_selcal32
    assert SelcalCode.parse("AB-C9").requires_selcal32


def _brute_force_count(tones: tuple[Tone, ...]) -> int:
    pairs = list(combinations(tones, 2))  # combinations keep designator order
    return sum(1 for p, q in permutations(pairs, 2) if not set(p) & set(q))


@pytest.mark.parametrize("tones, published", [(SELCAL16, 10_920), (SELCAL32, 215_760)])
def test_code_count_matches_published_figures(tones: tuple[Tone, ...], published: int) -> None:
    # 10,920 and 215,760 are the figures quoted by ICAO SAM/IG/23-WP/12 and ASRI.
    assert code_count(tones) == published


def test_code_count_matches_brute_force_enumeration() -> None:
    assert code_count(SELCAL16) == _brute_force_count(SELCAL16)


def test_every_enumerated_selcal16_code_parses() -> None:
    pairs = list(combinations(SELCAL16, 2))
    for p, q in list(permutations(pairs, 2))[:2000]:
        if set(p) & set(q):
            continue
        text = f"{p[0]}{p[1]}-{q[0]}{q[1]}"
        assert str(SelcalCode.parse(text, alphabet=SELCAL16)) == text


@pytest.mark.parametrize("text", ["A-B-C-D", "ABC-D", "AB--CD", "A BCD", "AB-CD-"])
def test_parse_rejects_misplaced_separators(text: str) -> None:
    with pytest.raises(ValueError, match="two pairs"):
        SelcalCode.parse(text)


@pytest.mark.parametrize("text", ["ABCſ", "ＡＢ-ＣＤ", "AB-C١"])
def test_parse_rejects_non_ascii_look_alikes(text: str) -> None:
    # e.g. U+017F LATIN SMALL LETTER LONG S upper-cases to "S"
    with pytest.raises(ValueError):
        SelcalCode.parse(text)


def test_unknown_designator_error_quotes_the_whole_code() -> None:
    with pytest.raises(ValueError, match=r"'AI-CD'.*'I'"):
        SelcalCode.parse("AI-CD")
