# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Decimated sample rates reach the DSP code as exact ints, not floats."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pytest
from scipy import signal

from selcald import analyze, dsp, receiver, spectrum

pytestmark = pytest.mark.filterwarnings(
    "ignore:Chunk \\(non-data\\) not understood:scipy.io.wavfile.WavFileWarning",
    "ignore:FigureCanvasAgg is non-interactive:UserWarning",
    "ignore:The set_tight_layout function:PendingDeprecationWarning",
)


def _spy(monkeypatch: pytest.MonkeyPatch, owner: object, name: str,
         rate_of: Callable[..., Any]) -> list[Any]:
    seen: list[Any] = []
    real = getattr(owner, name)

    def wrapper(*args: Any, **kwargs: Any) -> Any:
        seen.append(rate_of(*args, **kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(owner, name, wrapper)
    return seen


@pytest.mark.parametrize("run", [analyze.analyze, receiver.receiver], ids=["analyze", "receiver"])
def test_template_rate_is_int_after_decimation(run: Callable[[str], None], sample_wav: Path,
                                               monkeypatch: pytest.MonkeyPatch) -> None:
    rates = _spy(monkeypatch, dsp, "tone", lambda f, n, rate, **kw: rate)
    run(str(sample_wav))  # 44100 Hz -> decimate by 4
    plt.close("all")
    assert rates and all(type(r) is int and r == 11025 for r in rates)


def test_spectrum_rate_is_int_after_decimation(sample_wav: Path,
                                               monkeypatch: pytest.MonkeyPatch) -> None:
    rates = _spy(monkeypatch, signal, "welch", lambda x, fs, **kw: fs)
    spectrum.spectrum(str(sample_wav))  # 44100 Hz -> decimate by 12
    plt.close("all")
    assert rates == [3675] and type(rates[0]) is int
