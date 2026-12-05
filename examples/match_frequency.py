# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

"""Plot the matched-filter response of 2000-sample reference tones
against test tones swept +/-20 Hz around five carriers.

Run with: uv run python examples/match_frequency.py
"""
from __future__ import print_function
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt

from selcald import dsp

RATE = 44100


# tone synthesis
def tone(freq, n_samples, amp=1, rate=RATE):
    return dsp.tone(freq, n_samples, rate, amp)


fig, ax = plt.subplots(1, 1, sharex=True)

for carrier in [312, 473, 716, 1084, 1479]:
    print("carrier = ", carrier)

    freqs = range(carrier-20, carrier+22, 2)
    sig = tone(carrier * 1.0, 2000)  # Reference tone
    response = []

    for freq in freqs:
        sig_tx = tone(freq * 1.0, 2000)  # Test tone
        resp = np.abs(signal.correlate(sig, sig_tx, mode='same'))
        response.append(resp.sum())

    ax.semilogy(freqs, response, label='tone = {}'.format(carrier))
    ax.set_title('Matched filter response')

    # ax.axvline(626.67, ls=':')  # Guardband markers
    # ax.axvline(695.01, ls=':')

    ax.legend(loc='best')
    ax.margins(0, 0.1)

fig.set_tight_layout(True)
plt.show()
