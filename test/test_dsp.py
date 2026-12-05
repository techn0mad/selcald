# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
from pathlib import Path

import numpy as np
import pytest

from selcald import dsp


@pytest.mark.parametrize("rate", [11025, 11025.0, 9600.0, 44100])
def test_tone_has_exact_sample_count_for_int_and_float_rates(rate: float) -> None:
    # The old np.linspace-based synthesizers crashed on any float sample count.
    assert len(dsp.tone(312.6, 2000, rate)) == 2000


def test_tone_samples_are_spaced_one_sample_period_apart() -> None:
    rate, freq, amp = 11025, 716.1, 3.0
    k = np.arange(100)
    expected = amp * np.sin(2 * np.pi * freq * k / rate)
    np.testing.assert_allclose(dsp.tone(freq, 100, rate, amp=amp), expected, atol=1e-12)


def test_tone_spectral_peak_is_at_requested_frequency() -> None:
    rate = 11025
    data = dsp.tone(400.0, rate, rate)  # 1 s -> 1 Hz FFT bins
    assert np.argmax(np.abs(np.fft.rfft(data))) == 400


def test_zero_frequency_is_silence() -> None:
    assert not dsp.tone(0, 500, 11025, amp=32767.0).any()
    assert not dsp.tone(0.0, 500, 11025, amp=32767.0).any()


def test_zero_length_tone_is_empty() -> None:
    assert dsp.tone(312.6, 0, 11025).shape == (0,)


def test_fractional_sample_count_is_rejected() -> None:
    with pytest.raises(TypeError):
        dsp.tone(312.6, 2000.5, 11025)  # type: ignore[arg-type]


def test_negative_sample_count_is_rejected() -> None:
    with pytest.raises(ValueError):
        dsp.tone(312.6, -1, 11025)


# --- bandpass ---------------------------------------------------------------


def _gain_db(freq: float, rate: int = 11025) -> float:
    x = dsp.tone(freq, rate * 2, rate)  # 2 s
    y = dsp.bandpass(x, 270, 1700, rate, order=8)
    steady = slice(rate, None)  # skip the filter's start-up transient
    return float(20 * np.log10(np.std(y[steady]) / np.std(x[steady])))


@pytest.mark.parametrize("freq", [312.6, 716.1, 1479.1])
def test_bandpass_passes_selcal_tones(freq: float) -> None:
    assert abs(_gain_db(freq)) < 0.5


@pytest.mark.parametrize("rate", [22050, 44100, 48000])
def test_bandpass_is_stable_at_full_audio_rates(rate: int) -> None:
    # An order-8 (b, a) design is marginal at 22.05 kHz and diverges to NaN
    # at 44.1/48 kHz; only the latter two fail with (b, a).
    assert abs(_gain_db(716.1, rate)) < 0.5
    assert _gain_db(3500.0, rate) < -20


@pytest.mark.parametrize("freq", [60.0, 150.0, 2500.0, 3500.0])
def test_bandpass_rejects_out_of_band(freq: float) -> None:
    assert _gain_db(freq) < -20


def test_bandpass_preserves_length() -> None:
    x = np.random.default_rng(0).standard_normal(1234)
    assert dsp.bandpass(x, 270, 1700, 11025).shape == x.shape


# --- decimate ---------------------------------------------------------------

TABLE = {44100: 4, 22050: 2, 11025: 1}


def test_decimate_applies_factor_and_returns_int_rate() -> None:
    x = dsp.tone(500.0, 44100, 44100)
    y, rate = dsp.decimate(x, 44100, TABLE)
    assert rate == 11025 and type(rate) is int
    assert len(y) == 11025


def test_decimate_factor_one_is_passthrough() -> None:
    x = np.arange(10.0)
    y, rate = dsp.decimate(x, 11025, TABLE)
    assert rate == 11025
    np.testing.assert_array_equal(y, x)


def test_decimate_preserves_in_band_tone() -> None:
    x = dsp.tone(716.1, 44100, 44100)
    y, rate = dsp.decimate(x, 44100, TABLE)
    spectrum = np.abs(np.fft.rfft(y))
    assert np.argmax(spectrum) * rate / len(y) == pytest.approx(716.1, abs=1.0)


def test_decimate_rejects_unsupported_rate() -> None:
    with pytest.raises(dsp.UnsupportedSampleRate, match="8000"):
        dsp.decimate(np.zeros(10), 8000, TABLE)
    assert issubclass(dsp.UnsupportedSampleRate, ValueError)


def _tables() -> list[tuple[str, int, int]]:
    from selcald import spectrum

    return [
        (name, rate, factor)
        for name, table in [
            ("correlator", dsp.CORRELATOR_DECIMATION),
            ("spectrum", spectrum.DECIMATION),
        ]
        for rate, factor in sorted(table.items())
    ]


@pytest.mark.parametrize("name, rate, factor", _tables())
def test_decimation_tables_divide_exactly(name: str, rate: int, factor: int) -> None:
    assert rate % factor == 0


# --- pink noise ---------------------------------------------------------------


def _reference_voss(rng: np.random.Generator, nrows: int, ncols: int) -> np.ndarray:
    """Straightforward loop version of the Voss-McCartney algorithm."""
    array = np.full((nrows, ncols), np.nan)
    array[0, :] = rng.random(ncols)
    array[:, 0] = rng.random(nrows)
    cols = rng.geometric(0.5, nrows)
    cols[cols >= ncols] = 0
    rows = rng.integers(nrows, size=nrows)
    array[rows, cols] = rng.random(nrows)
    for r in range(1, nrows):  # forward-fill each column
        for c in range(ncols):
            if np.isnan(array[r, c]):
                array[r, c] = array[r - 1, c]
    noise: np.ndarray = array.sum(axis=1) - ncols / 2
    return noise


def test_pink_noise_matches_reference_algorithm() -> None:
    got = dsp.pink_noise(500, ncols=16, rng=np.random.default_rng(42))
    want = _reference_voss(np.random.default_rng(42), 500, 16)
    np.testing.assert_allclose(got, want)


def test_pink_noise_shape_and_finite() -> None:
    x = dsp.pink_noise(10_000)
    assert x.shape == (10_000,)
    assert np.isfinite(x).all()


def test_pink_noise_is_roughly_zero_mean() -> None:
    x = dsp.pink_noise(100_000, rng=np.random.default_rng(1))
    assert abs(x.mean()) < 0.5  # sum of 16 U(0,1) sources minus 8


def test_pink_noise_spectrum_falls_about_10db_per_decade() -> None:
    from scipy import signal as sps

    x = dsp.pink_noise(2**18, rng=np.random.default_rng(2))
    f, psd = sps.welch(x, fs=1.0, nperseg=4096)
    band = (f > 1e-3) & (f < 1e-1)
    slope = np.polyfit(np.log10(f[band]), np.log10(psd[band]), 1)[0]
    assert -1.3 < slope < -0.7  # 1/f noise has slope -1


@pytest.mark.parametrize("nrows, ncols", [(0, 16), (-1, 16), (10, 0)])
def test_pink_noise_rejects_empty_shape(nrows: int, ncols: int) -> None:
    with pytest.raises(ValueError):
        dsp.pink_noise(nrows, ncols)


# --- read_wav -------------------------------------------------------------------


@pytest.mark.filterwarnings("ignore:Chunk \\(non-data\\) not understood")
def test_read_wav_returns_rate_and_mono_samples(sample_wav_11k: Path) -> None:
    rate, data = dsp.read_wav(sample_wav_11k)
    assert rate == 11025 and type(rate) is int
    assert data.ndim == 1 and len(data) == 29237


def test_read_wav_rejects_stereo(tmp_path: Path) -> None:
    from scipy.io import wavfile

    wav = tmp_path / "stereo.wav"
    wavfile.write(wav, 11025, np.zeros((100, 2), dtype=np.int16))
    with pytest.raises(dsp.BadWavFile, match="expected a mono WAV, got 2 channels"):
        dsp.read_wav(wav)


def test_read_wav_rejects_non_wav(tmp_path: Path) -> None:
    junk = tmp_path / "junk.wav"
    junk.write_text("hello, not audio")
    with pytest.raises(dsp.BadWavFile, match="junk.wav"):
        dsp.read_wav(junk)


def test_read_wav_missing_file_is_oserror(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        dsp.read_wav(tmp_path / "missing.wav")


def test_input_errors_share_a_base_class() -> None:
    assert issubclass(dsp.BadWavFile, dsp.InputError)
    assert issubclass(dsp.UnsupportedSampleRate, dsp.InputError)
    assert issubclass(dsp.InputError, ValueError)
