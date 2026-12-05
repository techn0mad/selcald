# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Each analysis tool uses exactly the shared SELCAL tone table."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pytest

from selcald import analyze, dsp, receiver, spectrum
from selcald.tones import Tone

pytestmark = pytest.mark.filterwarnings(
    "ignore:Chunk \\(non-data\\) not understood:scipy.io.wavfile.WavFileWarning",
    "ignore:FigureCanvasAgg is non-interactive:UserWarning",
    "ignore:The set_tight_layout function:PendingDeprecationWarning",
)

FREQS = [t.frequency for t in Tone]


@pytest.mark.parametrize("run", [analyze.analyze, receiver.receiver], ids=["analyze", "receiver"])
def test_templates_cover_tone_table(run: Callable[[str], None], sample_wav_11k: Path,
                                    monkeypatch: pytest.MonkeyPatch) -> None:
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
    analyze.analyze(str(sample_wav_11k))
    axes = plt.gcf().axes
    plt.close("all")
    assert len(axes) == len(Tone)
    assert all(len(ax.lines) == 2 for ax in axes)  # correlation + its average
