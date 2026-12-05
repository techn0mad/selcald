# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from scipy import signal

from selcald import dsp
from selcald.tones import DEFAULT_ALPHABET, Tone

FRAME = 0.1  # Frame time in seconds

FLT_LEN = 2000  # Samples
AMPLITUDE = 32767.0  # Template peak (full-scale int16)


# analyze wav file
def analyze(file_name: str, alphabet: tuple[Tone, ...] = DEFAULT_ALPHABET) -> Figure:
    """Correlate a recording against each SELCAL tone over the whole file.

    Prints one log10 correlation score per tone and returns a figure with
    one correlation trace per tone.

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

    sig_noise, sig_rate = dsp.decimate(sig_noise, sig_rate, dsp.CORRELATOR_DECIMATION)
    print("length after decimation: ", len(sig_noise))

    sig_noise = dsp.bandpass(sig_noise, 270, 1700, sig_rate, order=8)

    correlations = []
    for tone in alphabet:
        template = dsp.tone(tone.frequency, FLT_LEN, sig_rate, amp=AMPLITUDE)
        corr = np.abs(signal.correlate(sig_noise, template, mode="same"))
        correlations.append(corr)
        print(f"{tone.designator}: {dsp.log_score(corr)}")

    # 0.3 in per panel: matplotlib's default 4.8 in height for 16 tones, more for
    # 32 (which wouldn't otherwise fit a tight layout).
    fig, axes = plt.subplots(
        len(correlations), 1, sharex=True, sharey=True, figsize=(6.4, 0.3 * len(correlations))
    )
    for ax, corr in zip(axes, correlations, strict=True):
        ax.plot(corr)
        ax.axhline(np.average(corr), ls=":")
        ax.axis("off")

    fig.set_layout_engine("tight")
    return fig
