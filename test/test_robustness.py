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


def _silence(tmp_path: Path) -> Path:
    return _wav(tmp_path, "silent.wav", 11025, np.zeros(3 * 11025, dtype=np.int16))


@pytest.mark.parametrize("tool", TOOLS)
def test_silent_input_is_analysed_not_an_error(tool: str, tmp_path: Path) -> None:
    image = tmp_path / "plot.png"
    assert main([tool, str(_silence(tmp_path)), "--save", str(image)]) == 0
    assert image.stat().st_size > 0


def test_analyze_scores_silence_as_minus_infinity(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["analyze", str(_silence(tmp_path)), "--no-plot"])
    scores = [line for line in capsys.readouterr().out.splitlines() if line[1:3] == ": "]
    assert len(scores) == 16
    assert all(line.endswith(": -inf") for line in scores)


def test_receiver_brackets_nothing_in_silent_frames(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["receiver", str(_silence(tmp_path)), "--no-plot"])
    frames = [line for line in capsys.readouterr().out.splitlines() if line.strip()[:1].isdigit()]
    assert len(frames) == -(-3 * 11025 // 1102)  # 30 full frames + 1 partial
    assert not any("[" in line for line in frames)


def test_receiver_has_no_empty_frame_for_exact_multiple_length(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    noise = (np.random.default_rng(0).standard_normal(30 * 1102) * 1000).astype(np.int16)
    wav = _wav(tmp_path, "multiple.wav", 11025, noise)  # exactly 30 frames of 1102 samples
    assert main(["receiver", str(wav), "--no-plot"]) == 0
    frames = [line for line in capsys.readouterr().out.splitlines() if line.strip()[:1].isdigit()]
    assert len(frames) == 30


def test_receiver_handles_scores_below_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Very quiet float audio: every log10 correlation is negative.
    quiet = (np.random.default_rng(1).standard_normal(3 * 11025) * 1e-10).astype(np.float32)
    wav = _wav(tmp_path, "quiet.wav", 11025, quiet)
    assert main(["receiver", str(wav), "--no-plot"]) == 0
    frames = [line for line in capsys.readouterr().out.splitlines() if line.strip()[:1].isdigit()]
    assert all(line.count("[") == 2 for line in frames)
