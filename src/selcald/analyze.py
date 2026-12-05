# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

# Run with "ipython -i --matplotlib=qt analyze.py <file>.wav"
#
from __future__ import print_function
import sys
import numpy as np
# import pandas as pd
from scipy import signal
import matplotlib.pyplot as plt
from scipy.io.wavfile import read
from scipy.signal import butter, lfilter
from math import log10

from selcald import dsp
from selcald.tones import Tone

FRAME = 0.1  # Frame time in seconds

FLT_LEN = 2000  # Samples
AMPLITUDE = 32767.0  # Template peak (full-scale int16)


# Shamelessly lifted from
# https://scipy.github.io/old-wiki/pages/Cookbook/ButterworthBandpass
def butter_bandpass(lowcut, highcut, fs, order=5):
    nyq = 0.5 * fs
    low = lowcut / nyq
    high = highcut / nyq
    b, a = butter(order, [low, high], btype='band')
    return b, a


def butter_bandpass_filter(data, lowcut, highcut, fs, order=5):
    b, a = butter_bandpass(lowcut, highcut, fs, order=order)
    y = lfilter(b, a, data)
    return y


# analyze wav file
def analyze(file_name):
    try:
        sig_rate, sig_noise = read(file_name)
    except Exception:
        print('Error opening {}'.format(file_name))
        return

    print('file: ', file_name, ' rate: ', sig_rate, ' len: ', len(sig_noise))

    if sig_rate == 44100:
        decimate = 4  # rate = 11025, Fmax = 5512.5 Hz
    elif sig_rate == 48000:
        decimate = 5  # rate = 9600, Fmax = 4800 Hz
    elif sig_rate == 22050:
        decimate = 2  # rate = 11025, Fmax = 5512.5 Hz
    elif sig_rate == 11025:
        decimate = 1  # rate = 11025, Fmax = 5512.5 Hz
    else:
        print('Sample rate {} not supported.'.format(sig_rate))
        return

    if decimate > 1:
        sig_noise = signal.decimate(sig_noise, decimate)
        sig_rate = sig_rate // decimate
    print('length after decimation: ', len(sig_noise))

    sig_noise = butter_bandpass_filter(sig_noise, 270, 1700, sig_rate, order=8)

    correlations = []
    for tone in Tone:
        template = dsp.tone(tone.frequency, FLT_LEN, sig_rate, amp=AMPLITUDE)
        corr = np.abs(signal.correlate(sig_noise, template, mode='same'))
        correlations.append(corr)
        print('{}: {}'.format(tone.letter, log10(corr.sum())))

    fig, axes = plt.subplots(len(correlations), 1, sharex=True, sharey=True)
    for ax, corr in zip(axes, correlations):
        ax.plot(corr)
        ax.axhline(np.average(corr), ls=':')
        ax.axis('off')

    fig.set_tight_layout(True)
    fig.show()


if __name__ == "__main__":
    analyze(sys.argv[1])
