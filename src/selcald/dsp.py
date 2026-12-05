# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Shared signal-processing helpers."""

import operator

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
    nyquist = 0.5 * rate
    b, a = signal.butter(order, [low / nyquist, high / nyquist], btype='band')
    return signal.lfilter(b, a, data)
