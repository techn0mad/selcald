# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

"""Plot how the matched-filter response around 660 Hz narrows as the
template grows from 32 to 256 cycles.

Run with: uv run python examples/match_response.py
"""
from __future__ import print_function
import numpy as np
from scipy import signal
import matplotlib.pyplot as plt

from selcald import dsp

RATE = 44100


# tone synthesis: `cycles` whole periods of `freq`
def tone(freq, cycles, amp=1, rate=RATE):
    return dsp.tone(freq, round(cycles * rate / freq), rate, amp)


freqs = range(600, 722, 2)  # Frequency range

fig, ax = plt.subplots(1, 1, sharex=True)

for length in [32, 64, 100, 128, 256]:
    print("len = ", length)

    sig = tone(660.0, length)  # Reference tone
    response = []

    for freq in freqs:
        sig_tx = tone(freq * 1.0, length)  # Test tone
        resp = np.abs(signal.correlate(sig, sig_tx, mode='same'))
        response.append(resp.sum())

    ax.semilogy(freqs, response, label='len = {}'.format(length))
    ax.set_title('Matched filter response')

    ax.axvline(626.67, ls=':')  # Guardband markers
    ax.axvline(695.01, ls=':')

    ax.legend(loc='best')
    ax.margins(0, 0.1)

fig.set_tight_layout(True)
plt.show()
