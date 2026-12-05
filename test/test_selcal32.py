# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""End-to-end decoding of synthetic SELCAL calls with the 16- and 32-tone alphabets."""

from pathlib import Path

import numpy as np
import numpy.typing as npt
import pytest
from scipy.io import wavfile

from selcald import dsp
from selcald.cli import main
from selcald.codes import SelcalCode
from selcald.tones import Tone

RATES = [8000, 11025, 12000, 16000, 22050, 44100, 48000]

# Frames (100 ms) wholly inside each pulse: 0.25-1.25 s and 1.45-2.45 s.
FIRST_PULSE = range(4, 12)
SECOND_PULSE = range(17, 25)


def _call(tmp_path: Path, code: str, rate: int, offset_hz: float = 0.0) -> Path:
    """Write a synthetic call: 0.25 s silence, 1 s first pair, 0.2 s gap,
    1 s second pair, 0.25 s silence, in light noise. ``offset_hz`` shifts every
    tone by the same amount, as SSB mistuning does."""
    (a, b), (c, d) = SelcalCode.parse(code).pulses

    def pulse(*tones: Tone) -> npt.NDArray[np.float64]:
        out = np.zeros(rate)
        for tone in tones:
            out += dsp.tone(tone.frequency + offset_hz, rate, rate)
        return out

    signal = np.concatenate(
        [np.zeros(rate // 4), pulse(a, b), np.zeros(rate // 5), pulse(c, d), np.zeros(rate // 4)]
    )
    signal += np.random.default_rng(rate).standard_normal(len(signal)) * 0.1
    path = tmp_path / f"{code}-{rate}-{offset_hz:+g}.wav"
    wavfile.write(path, rate, (signal * 8000).astype(np.int16))
    return path


def _analyze_top4(wav: Path, capsys: pytest.CaptureFixture[str], *args: str) -> set[str]:
    assert main(["analyze", str(wav), "--no-plot", *args]) == 0
    scores = {}
    for line in capsys.readouterr().out.splitlines():
        designator, sep, value = line.partition(": ")
        if sep and len(designator) == 1:
            scores[designator] = float(value)
    return set(sorted(scores, key=scores.__getitem__)[-4:])


def _receiver_picks(
    wav: Path, capsys: pytest.CaptureFixture[str], *args: str
) -> dict[int, set[str]]:
    assert main(["receiver", str(wav), "--no-plot", *args]) == 0
    lines = capsys.readouterr().out.splitlines()
    header = next(line for line in lines if line.lstrip().startswith("Index")).split()[1:]
    picks = {}
    for line in lines:
        index, sep, rest = line.partition(":")
        if sep and index.strip().isdigit():
            cells = rest.replace("]", "] ").replace("[", " [").split()
            picks[int(index)] = {header[i] for i, c in enumerate(cells) if c.startswith("[")}
    return picks


# "T1-X9" uses only SELCAL 32 tones; in "AT-BU" each pulse holds two adjacent
# SELCAL 32 tones, only ~5.3 % apart (the hardest case to separate).
@pytest.mark.parametrize("code", ["T1-X9", "AT-BU"])
@pytest.mark.parametrize("rate", RATES)
def test_analyze_decodes_selcal32_calls(
    code: str, rate: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wav = _call(tmp_path, code, rate)
    expected = {t.designator for t in SelcalCode.parse(code).tones}
    assert _analyze_top4(wav, capsys, "--alphabet", "32") == expected


@pytest.mark.parametrize("code", ["T1-X9", "AT-BU"])
@pytest.mark.parametrize("rate", RATES)
def test_receiver_follows_selcal32_pulses(
    code: str, rate: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (a, b), (c, d) = SelcalCode.parse(code).pulses
    picks = _receiver_picks(_call(tmp_path, code, rate), capsys, "--alphabet", "32")
    assert all(picks[f] == {a.designator, b.designator} for f in FIRST_PULSE)
    assert all(picks[f] == {c.designator, d.designator} for f in SECOND_PULSE)


# --- frequency error: the cost of the 32-tone alphabet ----------------------------
#
# analyze's 2000-sample templates are narrowband. With 32 tones the nearest
# neighbour can be only 16.6 Hz away (A/T), and once a constant offset exceeds
# about 4 Hz neighbours can outscore the real tones (erratically: at 11025 Hz
# +/-5 and +/-6 Hz fail but +7 Hz succeeds). The 16-tone alphabet, with
# neighbours 34 Hz or more away, decoded at least +/-10 Hz at every rate tested
# (+/-30 Hz at 11025 and 44100 Hz). These tests pin that trade-off at 11025 Hz,
# using offsets with comfortable score margins.


@pytest.mark.parametrize("offset_hz", [-4, -2, 2, 4])
def test_small_offsets_decode_with_32_tones(
    offset_hz: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wav = _call(tmp_path, "AB-CD", 11025, offset_hz)
    assert _analyze_top4(wav, capsys, "--alphabet", "32") == set("ABCD")


@pytest.mark.parametrize("offset_hz", [-10, -6, -5, 5, 6, 10, 20])
def test_larger_offsets_need_the_16_tone_alphabet(
    offset_hz: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why the default is 16 tones: it still decodes these; 32 tones don't.
    wav = _call(tmp_path, "AB-CD", 11025, offset_hz)
    assert _analyze_top4(wav, capsys) == set("ABCD")
    assert _analyze_top4(wav, capsys, "--alphabet", "32") != set("ABCD")
