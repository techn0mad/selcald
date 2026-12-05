# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Shared signal-processing helpers."""

import math
import operator
from collections.abc import Mapping
from os import PathLike
from typing import Any

import numpy as np
import numpy.typing as npt
from scipy import signal
from scipy.io import wavfile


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


def log_score(correlation: npt.ArrayLike) -> float:
    """log10 of the summed magnitude of a cross-correlation; ``-inf`` if it is
    zero everywhere (e.g. digital silence)."""
    total = float(np.abs(np.asarray(correlation, dtype=np.float64)).sum())
    return math.log10(total) if total > 0 else -math.inf


def log_correlation(samples: npt.ArrayLike, template: npt.ArrayLike) -> float:
    """``log_score`` of the cross-correlation of ``samples`` with ``template``
    (same-length output)."""
    x = np.asarray(samples, dtype=np.float64)
    t = np.asarray(template, dtype=np.float64)
    return log_score(signal.correlate(x, t, mode="same"))


def bandpass(
    data: npt.ArrayLike, low: float, high: float, rate: float, order: int = 8
) -> npt.NDArray[np.float64]:
    """Butterworth band-pass filter.

    Args:
        data: Input samples.
        low: Lower -3 dB edge in Hz.
        high: Upper -3 dB edge in Hz.
        rate: Sample rate in Hz.
        order: Filter order (the band-pass design has twice as many poles).
    """
    # Second-order sections: the equivalent (b, a) polynomial form has poles
    # on or outside the unit circle for this design from 22.05 kHz up
    # (marginal there; diverges to NaN at 44.1 and 48 kHz).
    sos = signal.butter(order, [low, high], btype="band", fs=rate, output="sos")
    # sosfilt promotes integer input to float64 anyway; converting first also
    # keeps the argument type precise for older NumPy/SciPy stubs.
    samples = np.asarray(data, dtype=np.float64)
    filtered: npt.NDArray[np.float64] = signal.sosfilt(sos, samples)
    return filtered


# Decimation factors used by the correlating tools (analyze, receiver):
# input rate -> factor, giving ~11 kHz (9.6 kHz for 48 kHz input).
CORRELATOR_DECIMATION: Mapping[int, int] = {
    44100: 4,  # -> 11025 Hz, Fmax 5512.5 Hz
    48000: 5,  # -> 9600 Hz, Fmax 4800 Hz
    22050: 2,  # -> 11025 Hz
    16000: 1,  # unchanged (selcald record's rate)
    12000: 1,  # unchanged (KiwiSDR's native rate)
    11025: 1,  # unchanged
    8000: 1,  # unchanged, Fmax 4000 Hz
}


class InputError(ValueError):
    """The input recording can't be analysed (bad file, format or rate)."""


class BadWavFile(InputError):
    """The file isn't a readable mono WAV recording."""


class UnsupportedSampleRate(InputError):
    """The input sample rate has no entry in the decimation table."""

    def __init__(self, rate: int) -> None:
        super().__init__(f"Sample rate {rate} not supported.")
        self.rate = rate


def decimate(
    data: npt.ArrayLike, rate: int, factors: Mapping[int, int]
) -> tuple[npt.NDArray[Any], int]:
    """Downsample ``data`` by the factor ``factors[rate]``.

    Returns:
        The decimated samples (float64) and the new integer sample rate.
        A factor of 1 returns the input unchanged, keeping its dtype.

    Raises:
        UnsupportedSampleRate: if ``rate`` is not a key of ``factors``.
    """
    try:
        factor = factors[rate]
    except KeyError:
        raise UnsupportedSampleRate(rate) from None
    if factor == 1:
        return np.asarray(data), rate
    # decimate promotes integer input to float64 anyway (see bandpass).
    samples = np.asarray(data, dtype=np.float64)
    decimated: npt.NDArray[np.float64] = signal.decimate(samples, factor)
    return decimated, rate // factor


def pink_noise(
    nrows: int, ncols: int = 16, rng: np.random.Generator | None = None
) -> npt.NDArray[np.float64]:
    """Generate approximately 1/f (pink) noise with the Voss-McCartney algorithm.

    See http://www.dsprelated.com/showarticle/908.php

    Args:
        nrows: Number of samples to generate.
        ncols: Number of random sources to sum; more gives a wider 1/f range.
        rng: Random generator (default: a fresh ``np.random.default_rng()``).

    Returns:
        ``nrows`` samples, roughly zero-mean.
    """
    if nrows < 1 or ncols < 1:
        raise ValueError(f"nrows and ncols must be >= 1, got {nrows}, {ncols}")
    rng = np.random.default_rng() if rng is None else rng
    array = np.full((nrows, ncols), np.nan)
    array[0, :] = rng.random(ncols)
    array[:, 0] = rng.random(nrows)

    # the total number of changes is nrows
    cols = rng.geometric(0.5, nrows)
    cols[cols >= ncols] = 0
    rows = rng.integers(nrows, size=nrows)
    array[rows, cols] = rng.random(nrows)

    # Forward-fill each column: replace NaN with the last value above it.
    last = np.where(np.isnan(array), 0, np.arange(nrows)[:, None])
    np.maximum.accumulate(last, axis=0, out=last)
    array = array[last, np.arange(ncols)]

    noise: npt.NDArray[np.float64] = array.sum(axis=1) - ncols / 2
    return noise


# Length of one receiver frame. The shortest recording the tools accept is one
# frame, int(rate * FRAME_SECONDS) samples, which is also well above the length
# SciPy's decimation filter needs.
FRAME_SECONDS = 0.1
MIN_SECONDS = FRAME_SECONDS


def frame_samples(rate: int) -> int:
    """Number of samples in one receiver frame at ``rate`` Hz."""
    return int(rate * FRAME_SECONDS)


def read_wav(path: str | PathLike[str]) -> tuple[int, npt.NDArray[Any]]:
    """Read a mono WAV file.

    Returns:
        The sample rate in Hz and the 1-D sample array (dtype as stored).

    Raises:
        OSError: if the file can't be opened.
        BadWavFile: if it isn't a valid WAV file, has more than one channel,
            is shorter than one frame (MIN_SECONDS), or contains NaN or
            infinite samples.
    """
    try:
        rate, data = wavfile.read(path)
    except ValueError as exc:
        raise BadWavFile(f"{path}: not a readable WAV file ({exc})") from exc
    if data.ndim != 1:
        raise BadWavFile(f"{path}: expected a mono WAV, got {data.shape[1]} channels")
    rate = int(rate)
    needed = frame_samples(rate)
    if len(data) < needed:
        raise BadWavFile(
            f"{path}: recording too short ({len(data)} samples); need at least"
            f" {needed} samples ({MIN_SECONDS} s at {rate} Hz)"
        )
    if data.dtype.kind == "f" and not np.isfinite(data).all():
        raise BadWavFile(f"{path}: contains NaN or infinite samples")
    return rate, data
