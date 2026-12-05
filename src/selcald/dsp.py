# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Shared signal-processing helpers."""

import operator
from collections.abc import Mapping

import numpy as np
import numpy.typing as npt
from scipy import signal


def tone(freq: float, n_samples: int, rate: float, amp: float = 1.0) -> npt.NDArray[np.float64]:
    """Synthesize a sine tone.

    Args:
        freq: Tone frequency in Hz. 0 gives silence.
        n_samples: Exact number of samples to produce (a whole number).
        rate: Sample rate in Hz (int or float).
        amp: Peak amplitude.

    Returns:
        ``amp * sin(2*pi*freq*k/rate)`` for ``k = 0 .. n_samples-1``.
    """
    n = operator.index(n_samples)
    if n < 0:
        raise ValueError(f"n_samples must be >= 0, got {n}")
    t = np.arange(n) / rate
    return amp * np.sin(2 * np.pi * freq * t)


def bandpass(data: npt.ArrayLike, low: float, high: float, rate: float,
             order: int = 8) -> npt.NDArray[np.float64]:
    """Butterworth band-pass filter.

    Args:
        data: Input samples.
        low: Lower -3 dB edge in Hz.
        high: Upper -3 dB edge in Hz.
        rate: Sample rate in Hz.
        order: Filter order (the band-pass design has twice as many poles).
    """
    # Second-order sections: the equivalent (b, a) polynomial form is
    # numerically unstable for this design at rates of 22.05 kHz and up.
    sos = signal.butter(order, [low, high], btype='band', fs=rate, output='sos')
    return signal.sosfilt(sos, data)


# Decimation factors used by the correlating tools (analyze, receiver):
# input rate -> factor, giving ~11 kHz (9.6 kHz for 48 kHz input).
CORRELATOR_DECIMATION: Mapping[int, int] = {
    44100: 4,   # -> 11025 Hz, Fmax 5512.5 Hz
    48000: 5,   # -> 9600 Hz, Fmax 4800 Hz
    22050: 2,   # -> 11025 Hz
    11025: 1,   # unchanged
}


class UnsupportedSampleRate(ValueError):
    """The input sample rate has no entry in the decimation table."""

    def __init__(self, rate: int) -> None:
        super().__init__(f"Sample rate {rate} not supported.")
        self.rate = rate


def decimate(data: npt.ArrayLike, rate: int,
             factors: Mapping[int, int]) -> tuple[npt.NDArray[np.float64], int]:
    """Downsample ``data`` by the factor ``factors[rate]``.

    Returns:
        The decimated samples and the new (integer) sample rate. A factor
        of 1 returns the input unchanged.

    Raises:
        UnsupportedSampleRate: if ``rate`` is not a key of ``factors``.
    """
    try:
        factor = factors[rate]
    except KeyError:
        raise UnsupportedSampleRate(rate) from None
    if factor == 1:
        return np.asarray(data), rate
    return signal.decimate(data, factor), rate // factor
