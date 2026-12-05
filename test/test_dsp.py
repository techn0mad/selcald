# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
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
    x = dsp.tone(freq, rate * 2, rate)            # 2 s
    y = dsp.bandpass(x, 270, 1700, rate, order=8)
    steady = slice(rate, None)                    # skip the filter's start-up transient
    return 20 * np.log10(np.std(y[steady]) / np.std(x[steady]))


@pytest.mark.parametrize("freq", [312.6, 716.1, 1479.1])
def test_bandpass_passes_selcal_tones(freq: float) -> None:
    assert abs(_gain_db(freq)) < 0.5


@pytest.mark.parametrize("freq", [60.0, 150.0, 2500.0, 3500.0])
def test_bandpass_rejects_out_of_band(freq: float) -> None:
    assert _gain_db(freq) < -20


def test_bandpass_preserves_length() -> None:
    x = np.random.default_rng(0).standard_normal(1234)
    assert dsp.bandpass(x, 270, 1700, 11025).shape == x.shape
