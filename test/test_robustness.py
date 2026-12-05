# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Edge-case inputs: very short, empty, silent and unusual recordings."""

from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from selcald import dsp
from selcald.cli import main

TOOLS = ["analyze", "receiver", "spectrum"]


def _wav(tmp_path: Path, name: str, rate: int, data: np.ndarray) -> Path:
    path = tmp_path / name
    wavfile.write(path, rate, data)
    return path


@pytest.mark.parametrize("n_samples", [0, 10, 1000])
def test_read_wav_rejects_recordings_shorter_than_one_frame(tmp_path: Path, n_samples: int) -> None:
    wav = _wav(tmp_path, "short.wav", 44100, np.zeros(n_samples, dtype=np.int16))
    with pytest.raises(dsp.BadWavFile, match=r"too short.*at least 0\.1 s"):
        dsp.read_wav(wav)


def test_read_wav_accepts_exactly_one_frame(tmp_path: Path) -> None:
    wav = _wav(tmp_path, "frame.wav", 44100, np.ones(4410, dtype=np.int16))
    rate, data = dsp.read_wav(wav)
    assert rate == 44100 and len(data) == 4410


@pytest.mark.parametrize("tool", TOOLS)
@pytest.mark.parametrize("n_samples", [0, 10])
def test_short_input_exits_1_with_clear_message(
    tool: str, n_samples: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wav = _wav(tmp_path, "short.wav", 44100, np.zeros(n_samples, dtype=np.int16))
    assert main([tool, str(wav), "--no-plot"]) == 1
    assert "too short" in capsys.readouterr().err
