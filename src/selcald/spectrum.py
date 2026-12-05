# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

from collections.abc import Mapping

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from scipy import signal

from selcald import dsp
from selcald.tones import DEFAULT_ALPHABET, Tone

# input rate -> decimation factor. scipy.signal.decimate's anti-alias filter
# passes up to 0.8 x the new Nyquist frequency, so the decimated rate must be
# at least 1700 / 0.4 = 4250 Hz to keep the whole 270-1700 Hz band (including
# SELCAL 32's top tone 9 at 1557.8 Hz) undistorted. Factors divide each rate
# exactly; 11025 Hz (odd) and 8000 Hz are used as is.
DECIMATION: Mapping[int, int] = {
    44100: 10,  # -> 4410 Hz, passband to 1764 Hz
    48000: 10,  # -> 4800 Hz, passband to 1920 Hz
    22050: 5,  # -> 4410 Hz
    16000: 2,  # -> 8000 Hz
    12000: 2,  # -> 6000 Hz
    11025: 1,  # unchanged
    8000: 1,  # unchanged
}

# Welch segment length: 2048 samples at the old 3675 Hz rate, ~1.8 Hz bins.
WELCH_SEGMENT_SECONDS = 2048 / 3675


# wav file spectrum
def spectrum(file_name: str, alphabet: tuple[Tone, ...] = DEFAULT_ALPHABET) -> Figure:
    """Plot the power spectrum of a recording with the SELCAL tones marked.

    Args:
        file_name: Mono WAV recording.
        alphabet: The tones to look for (default: the original 16; pass
            selcald.tones.SELCAL32 for SELCAL 32).

    Raises:
        OSError: if the file can't be opened.
        selcald.dsp.InputError: if it isn't a mono WAV file or its sample
            rate isn't supported.
    """
    sig_rate, sig_noise = dsp.read_wav(file_name)

    print("file: ", file_name, " rate: ", sig_rate, " len: ", len(sig_noise))

    sig_noise, sig_rate = dsp.decimate(sig_noise, sig_rate, DECIMATION)
    print("length after decimation: ", len(sig_noise))

    sig_noise = dsp.bandpass(sig_noise, 270, 1700, sig_rate, order=8)

    # Fixed-duration segments, so bin width and the per-bin noise floor don't
    # depend on the input rate; short recordings use the whole signal.
    nperseg = min(round(WELCH_SEGMENT_SECONDS * sig_rate), len(sig_noise))
    sig_f, welch_spec = signal.welch(
        sig_noise, sig_rate, nperseg=nperseg, nfft=65536, scaling="spectrum"
    )

    fig = plt.figure()
    plt.title(file_name)
    plt.xlabel("frequency [Hz]")
    plt.ylabel("PSD")
    plt.xlim(270, 1700)
    plt.ylim(1e-2, 1e7)
    for tone in alphabet:
        plt.axvline(tone.frequency, color="g")
        plt.axvspan(tone.frequency * 0.98, tone.frequency * 1.02, facecolor="r", alpha=0.5)
    plt.grid()

    # plt.semilogy(sig_f, welch_spec)
    plt.loglog(sig_f, welch_spec)
    plt.axhline(np.average(welch_spec), color="r")

    return fig
