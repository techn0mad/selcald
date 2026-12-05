# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""End-to-end smoke tests: the analysis tools run on real recordings."""

import runpy
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pytest

from selcald.analyze import analyze
from selcald.receiver import receiver
from selcald.spectrum import spectrum

pytestmark = pytest.mark.filterwarnings(
    "ignore:Chunk \\(non-data\\) not understood:scipy.io.wavfile.WavFileWarning",
    "ignore:FigureCanvasAgg is non-interactive:UserWarning",
)


@pytest.fixture(autouse=True)
def _close_figures() -> Iterator[None]:
    yield
    plt.close("all")


@pytest.mark.parametrize("wav", ["sample_wav", "sample_wav_11k"])
def test_analyze_runs(wav: str, request: pytest.FixtureRequest, capsys: pytest.CaptureFixture[str]) -> None:
    analyze(str(request.getfixturevalue(wav)))
    out = capsys.readouterr().out
    for letter in "ABCDEFGHJKLMPQRS":
        assert f"\n{letter}: " in out


@pytest.mark.parametrize("wav", ["sample_wav", "sample_wav_11k"])
def test_receiver_runs(wav: str, request: pytest.FixtureRequest, capsys: pytest.CaptureFixture[str]) -> None:
    receiver(str(request.getfixturevalue(wav)))
    assert "Index" in capsys.readouterr().out


@pytest.mark.parametrize("wav", ["sample_wav", "sample_wav_11k"])
def test_spectrum_runs(wav: str, request: pytest.FixtureRequest, capsys: pytest.CaptureFixture[str]) -> None:
    spectrum(str(request.getfixturevalue(wav)))
    assert "length after decimation" in capsys.readouterr().out


@pytest.mark.parametrize("module", ["selcald.correlate", "selcald.match_frequency", "selcald.match_response"])
def test_exploration_script_runs(module: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    runpy.run_module(module, run_name="__main__")


def test_analyze_ranks_transmitted_tones_highest(sample_wav_11k: Path,
                                                 capsys: pytest.CaptureFixture[str]) -> None:
    # test/live/abcd1.wav carries SELCAL code AB-CD (see test/live/README.md)
    analyze(str(sample_wav_11k))
    scores = {}
    for line in capsys.readouterr().out.splitlines():
        letter, sep, value = line.partition(": ")
        if sep and len(letter) == 1 and letter in "ABCDEFGHJKLMPQRS":
            scores[letter] = float(value)
    assert len(scores) == 16
    top4 = sorted(scores, key=scores.__getitem__, reverse=True)[:4]
    assert set(top4) == set("ABCD")


@pytest.mark.parametrize("run", [analyze, receiver, spectrum], ids=["analyze", "receiver", "spectrum"])
def test_unsupported_sample_rate_is_reported(run: Any, tmp_path: Path,
                                             capsys: pytest.CaptureFixture[str]) -> None:
    from scipy.io import wavfile

    wav = tmp_path / "8k.wav"
    wavfile.write(wav, 8000, np.zeros(8000, dtype=np.int16))
    assert run(str(wav)) is None
    assert "Sample rate 8000 not supported." in capsys.readouterr().out
