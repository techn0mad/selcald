# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Edge-case inputs: very short, empty, silent and unusual recordings."""

from pathlib import Path
from typing import Any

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
    with pytest.raises(dsp.BadWavFile, match=r"too short.*need at least 4410 samples \(0\.1 s"):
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
    assert len(scores) == 16  # default: the original 16 tones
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


# --- sample rates -------------------------------------------------------------

RATES = [8000, 11025, 12000, 16000, 22050, 44100, 48000]


def _selcal_ab_cd(rate: int) -> np.ndarray:
    """A synthetic SELCAL call AB-CD: 1 s A+B, 0.2 s gap, 1 s C+D, in light noise."""
    from selcald.tones import Tone

    def pulse(t1: Tone, t2: Tone) -> np.ndarray:
        return dsp.tone(t1.frequency, rate, rate) + dsp.tone(t2.frequency, rate, rate)

    gap = np.zeros(rate // 5)
    lead = np.zeros(rate // 4)
    call = np.concatenate([lead, pulse(Tone.A, Tone.B), gap, pulse(Tone.C, Tone.D), lead])
    noise = np.random.default_rng(rate).standard_normal(len(call)) * 0.1
    return ((call + noise) * 8000).astype(np.int16)


@pytest.mark.parametrize("rate", RATES)
def test_analyze_decodes_synthetic_call_at_every_supported_rate(
    rate: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wav = _wav(tmp_path, f"abcd-{rate}.wav", rate, _selcal_ab_cd(rate))
    assert main(["analyze", str(wav), "--no-plot"]) == 0
    scores = {}
    for line in capsys.readouterr().out.splitlines():
        letter, sep, value = line.partition(": ")
        if sep and len(letter) == 1:
            scores[letter] = float(value)
    assert sorted(sorted(scores, key=scores.__getitem__)[-4:]) == list("ABCD")


@pytest.mark.parametrize("rate", RATES)
def test_receiver_follows_the_two_tone_pairs(
    rate: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wav = _wav(tmp_path, f"abcd-{rate}.wav", rate, _selcal_ab_cd(rate))
    assert main(["receiver", str(wav), "--no-plot"]) == 0
    lines = capsys.readouterr().out.splitlines()
    header = next(line for line in lines if line.lstrip().startswith("Index")).split()[1:]
    picks = {}
    for line in lines:
        index, sep, rest = line.partition(":")
        if sep and index.strip().isdigit():
            cells = rest.replace("]", "] ").replace("[", " [").split()
            picks[int(index)] = {header[i] for i, c in enumerate(cells) if c.startswith("[")}
    # Frames 4-11 lie inside the A+B pulse (0.25-1.25 s), 17-24 inside C+D (1.45-2.45 s).
    assert all(picks[f] == {"A", "B"} for f in range(4, 12))
    assert all(picks[f] == {"C", "D"} for f in range(17, 25))


@pytest.mark.parametrize("rate", RATES)
def test_spectrum_accepts_every_supported_rate(rate: int, tmp_path: Path) -> None:
    wav = _wav(tmp_path, f"abcd-{rate}.wav", rate, _selcal_ab_cd(rate))
    assert main(["spectrum", str(wav), "--no-plot"]) == 0


def test_recorded_audio_rate_is_accepted_by_every_analysis_tool() -> None:
    from selcald import spectrum, stream

    assert stream.RATE in dsp.CORRELATOR_DECIMATION  # analyze, receiver
    assert stream.RATE in spectrum.DECIMATION


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_read_wav_rejects_non_finite_samples(tmp_path: Path, bad: float) -> None:
    data = np.zeros(11025, dtype=np.float32)
    data[100] = bad
    wav = _wav(tmp_path, "nonfinite.wav", 11025, data)
    with pytest.raises(dsp.BadWavFile, match="NaN or infinite"):
        dsp.read_wav(wav)


@pytest.mark.parametrize("rate", RATES)
def test_exactly_one_receiver_frame_is_accepted_by_every_tool(rate: int, tmp_path: Path) -> None:
    from selcald.receiver import FRAME_TIME

    n = int(rate * FRAME_TIME)  # the receiver's frame length in samples
    noise = (np.random.default_rng(rate).standard_normal(n) * 1000).astype(np.int16)
    wav = _wav(tmp_path, "one-frame.wav", rate, noise)
    for tool in TOOLS:
        assert main([tool, str(wav), "--no-plot"]) == 0, tool
    short = _wav(tmp_path, "short.wav", rate, noise[:-1])
    with pytest.raises(dsp.BadWavFile, match=f"need at least {n} samples"):
        dsp.read_wav(short)


@pytest.mark.parametrize("rate", RATES)
def test_spectrum_decimation_keeps_the_whole_band(rate: int) -> None:
    """Equal-amplitude tones across 270-1700 Hz, including SELCAL 32's top tone
    (9, 1557.8 Hz), come out of spectrum's decimation within 1 dB of tone A."""
    from scipy import signal as sps

    from selcald import spectrum

    freqs = [312.6, 1479.1, 1557.8, 1650.0]
    x = sum(dsp.tone(f, 3 * rate, rate) for f in freqs)
    y, r = dsp.decimate(x, rate, spectrum.DECIMATION)
    f, p = sps.welch(y, r, nperseg=2048, nfft=65536, scaling="spectrum")
    level = {fr: 10 * np.log10(p[np.argmin(abs(f - fr))]) for fr in freqs}
    for fr in freqs[1:]:
        assert abs(level[fr] - level[312.6]) < 1.0, f"{fr} Hz at {rate} Hz"


@pytest.mark.parametrize("rate", RATES)
def test_spectrum_resolution_is_independent_of_input_rate(
    rate: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Welch segments have a fixed duration, so bin width (and the per-bin noise
    floor) is the same whatever rate spectrum decimates to."""
    from scipy import signal as sps

    seen: list[float] = []
    real = sps.welch

    def spy(x: Any, fs: float, **kwargs: Any) -> Any:
        seen.append(fs / int(kwargs["nperseg"]))
        return real(x, fs, **kwargs)

    monkeypatch.setattr(sps, "welch", spy)
    wav = _wav(tmp_path, f"abcd-{rate}.wav", rate, _selcal_ab_cd(rate))
    assert main(["spectrum", str(wav), "--no-plot"]) == 0
    (bin_hz,) = seen
    assert bin_hz == pytest.approx(3675 / 2048, rel=0.01)
