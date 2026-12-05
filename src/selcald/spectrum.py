# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

# Run with "ipython -i --matplotlib=qt spectrum.py <file>.wav"
#
from __future__ import print_function
import sys
from collections.abc import Mapping
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt
from scipy.io.wavfile import read

from selcald import dsp
from selcald.tones import Tone

# input rate -> decimation factor, giving ~3.7 kHz (4.8 kHz for 48 kHz input),
# just above the 1700 Hz band-pass edge.
DECIMATION: Mapping[int, int] = {
    44100: 12,  # -> 3675 Hz, Fmax 1837.5 Hz
    48000: 10,  # -> 4800 Hz, Fmax 2400 Hz
    22050: 6,   # -> 3675 Hz
    11025: 3,   # -> 3675 Hz
}


# wav file spectrum
def spectrum(file_name):
    """Plot the power spectrum of a recording with the SELCAL tones marked.

    Raises:
        OSError, ValueError: if the WAV file cannot be read.
        selcald.dsp.UnsupportedSampleRate: for unsupported sample rates.
    """
    sig_rate, sig_noise = read(file_name)

    print('file: ', file_name, ' rate: ', sig_rate, ' len: ', len(sig_noise))

    sig_noise, sig_rate = dsp.decimate(sig_noise, sig_rate, DECIMATION)
    print('length after decimation: ', len(sig_noise))

    sig_noise = dsp.bandpass(sig_noise, 270, 1700, sig_rate, order=8)

    sig_f, welch_spec = signal.welch(sig_noise, sig_rate, nperseg=2048,
                                     nfft=65536, scaling='spectrum')

    fig = plt.figure()
    plt.title(file_name)
    plt.xlabel('frequency [Hz]')
    plt.ylabel('PSD')
    plt.xlim(270, 1700)
    plt.ylim([1e-2, 1e7])
    for tone in Tone:
        plt.axvline(tone.frequency, color='g')
        plt.axvspan(tone.frequency*0.98,
                    tone.frequency*1.02, facecolor='r', alpha=0.5)
    plt.grid()

    # plt.semilogy(sig_f, welch_spec)
    plt.loglog(sig_f, welch_spec)
    plt.axhline(np.average(welch_spec), color='r')

    return fig


if __name__ == "__main__":
    spectrum(sys.argv[1])
    plt.show()
