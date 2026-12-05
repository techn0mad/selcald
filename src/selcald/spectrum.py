# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

from collections.abc import Mapping

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from scipy import signal

from selcald import dsp
from selcald.tones import Tone

# input rate -> decimation factor, giving ~3.7 kHz (4.8 kHz for 48 kHz input),
# just above the 1700 Hz band-pass edge.
DECIMATION: Mapping[int, int] = {
    44100: 12,  # -> 3675 Hz, Fmax 1837.5 Hz
    48000: 10,  # -> 4800 Hz, Fmax 2400 Hz
    22050: 6,  # -> 3675 Hz
    16000: 4,  # -> 4000 Hz, Fmax 2000 Hz
    12000: 3,  # -> 4000 Hz
    11025: 3,  # -> 3675 Hz
    8000: 2,  # -> 4000 Hz
}


# wav file spectrum
def spectrum(file_name: str) -> Figure:
    """Plot the power spectrum of a recording with the SELCAL tones marked.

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

    # Short recordings: use the whole signal as one segment (what SciPy would
    # fall back to anyway, minus its warning).
    nperseg = min(2048, len(sig_noise))
    sig_f, welch_spec = signal.welch(
        sig_noise, sig_rate, nperseg=nperseg, nfft=65536, scaling="spectrum"
    )

    fig = plt.figure()
    plt.title(file_name)
    plt.xlabel("frequency [Hz]")
    plt.ylabel("PSD")
    plt.xlim(270, 1700)
    plt.ylim(1e-2, 1e7)
    for tone in Tone:
        plt.axvline(tone.frequency, color="g")
        plt.axvspan(tone.frequency * 0.98, tone.frequency * 1.02, facecolor="r", alpha=0.5)
    plt.grid()

    # plt.semilogy(sig_f, welch_spec)
    plt.loglog(sig_f, welch_spec)
    plt.axhline(np.average(welch_spec), color="r")

    return fig
