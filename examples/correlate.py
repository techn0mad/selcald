# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

"""Cross-correlate a pulsed Alfa tone buried in pink noise against a
reference tone, plot each stage, and write the noisy signal to test.wav.

Run with: uv run python examples/correlate.py
"""
from __future__ import print_function
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt
from scipy.io.wavfile import write

from selcald import dsp
from selcald.tones import Tone

RATE = 44100
Alpha = Tone.A.frequency


# tone synthesis: `seconds` long
def note(freq, seconds, amp=1, rate=RATE):
    return dsp.tone(freq, round(seconds * rate), rate, amp)


sig = note(Alpha, 0.10)
sig_tx = np.concatenate((note(0, 0.50),
                         note(Alpha, 0.20),
                         note(0, 0.10),
                         note(Alpha, 0.75),
                         note(0, 0.10),
                         note(Alpha, 0.10),
                         note(0, 0.10),))
# sig_noise = 0.33 * sig_tx + 0.66 * np.random.randn(len(sig_tx))
sig_noise = 0.50 * sig_tx + 0.50 * dsp.pink_noise(len(sig_tx))
corr = np.abs(signal.correlate(sig_noise, sig, mode='same'))

fig, (ax_orig, ax_sig, ax_noise, ax_corr) = plt.subplots(4, 1, sharex=True)

ax_orig.plot(sig)
ax_orig.set_title('Reference')

ax_sig.plot(sig_tx)
ax_sig.set_title('Signal without noise')

ax_noise.plot(sig_noise)
ax_noise.set_title('Signal with noise')

ax_corr.plot(corr)
ax_corr.axhline(np.average(corr), ls=':')
ax_corr.set_title('Cross-correlated with Reference')

ax_orig.margins(0, 0.1)

fig.set_tight_layout(True)
plt.show()

write('test.wav', 44100, sig_noise)
