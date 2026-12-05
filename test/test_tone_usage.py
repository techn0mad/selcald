# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Each analysis tool uses exactly the shared SELCAL tone table."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pytest

from selcald import analyze, dsp, receiver, spectrum
from selcald.tones import DEFAULT_ALPHABET, SELCAL32

pytestmark = pytest.mark.filterwarnings(
    "ignore:Chunk \\(non-data\\) not understood:scipy.io.wavfile.WavFileWarning",
    "ignore:FigureCanvasAgg is non-interactive:UserWarning",
)

# The tools default to the original 16 tones.
FREQS = [t.frequency for t in DEFAULT_ALPHABET]


@pytest.mark.parametrize("run", [analyze.analyze, receiver.receiver], ids=["analyze", "receiver"])
def test_templates_cover_tone_table(
    run: Callable[[str], None], sample_wav_11k: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[float] = []
    real = dsp.tone

    def spy(freq: float, *args: Any, **kwargs: Any) -> Any:
        seen.append(freq)
        return real(freq, *args, **kwargs)

    monkeypatch.setattr(dsp, "tone", spy)
    run(str(sample_wav_11k))
    plt.close("all")
    assert seen == FREQS


def test_spectrum_marks_every_tone(sample_wav_11k: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    marks: list[float] = []
    real = plt.axvline

    def spy(x: float = 0, *args: Any, **kwargs: Any) -> Any:
        marks.append(x)
        return real(x, *args, **kwargs)

    monkeypatch.setattr(plt, "axvline", spy)
    spectrum.spectrum(str(sample_wav_11k))
    plt.close("all")
    assert marks == FREQS


def test_analyze_plots_one_panel_per_tone(sample_wav_11k: Path) -> None:
    axes = analyze.analyze(str(sample_wav_11k)).axes
    plt.close("all")
    assert len(axes) == len(DEFAULT_ALPHABET)
    assert all(len(ax.lines) == 2 for ax in axes)  # correlation + its average


# --- choosing the alphabet ----------------------------------------------------

FREQS32 = [t.frequency for t in SELCAL32]


@pytest.mark.parametrize("run", [analyze.analyze, receiver.receiver], ids=["analyze", "receiver"])
def test_templates_cover_the_chosen_alphabet(
    run: Callable[..., Any], sample_wav_11k: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[float] = []
    real = dsp.tone

    def spy(freq: float, *args: Any, **kwargs: Any) -> Any:
        seen.append(freq)
        return real(freq, *args, **kwargs)

    monkeypatch.setattr(dsp, "tone", spy)
    run(str(sample_wav_11k), alphabet=SELCAL32)
    plt.close("all")
    assert seen == FREQS32


def test_analyze_prints_a_score_per_designator(
    sample_wav_11k: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fig = analyze.analyze(str(sample_wav_11k), alphabet=SELCAL32)
    plt.close("all")
    printed = [
        line.split(":")[0] for line in capsys.readouterr().out.splitlines() if line[1:3] == ": "
    ]
    assert printed == [t.designator for t in SELCAL32]
    assert len(fig.axes) == 32


def test_receiver_header_lists_the_chosen_alphabet(
    sample_wav_11k: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    receiver.receiver(str(sample_wav_11k), alphabet=SELCAL32)
    plt.close("all")
    header = next(
        line for line in capsys.readouterr().out.splitlines() if line.lstrip().startswith("Index")
    )
    assert header.split() == ["Index", *(t.designator for t in SELCAL32), "Avg"]


def test_spectrum_marks_the_chosen_alphabet(
    sample_wav_11k: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    marks: list[float] = []
    real = plt.axvline

    def spy(x: float = 0, *args: Any, **kwargs: Any) -> Any:
        marks.append(x)
        return real(x, *args, **kwargs)

    monkeypatch.setattr(plt, "axvline", spy)
    spectrum.spectrum(str(sample_wav_11k), alphabet=SELCAL32)
    plt.close("all")
    assert marks == FREQS32


def test_binsize_uses_the_chosen_alphabet() -> None:
    from selcald.binsize import SelcalParams

    params = SelcalParams(44100, alphabet=SELCAL32)
    assert params.selcal_tones == FREQS32
    assert params.log_tone_step == 0.0225
    assert len(params.tone_step) == 32
    assert params.calc_bin_error(4580) < 0
