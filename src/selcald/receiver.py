# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

import math

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.figure import Figure

from selcald import dsp
from selcald.tones import DEFAULT_ALPHABET, Tone

FRAME_TIME = dsp.FRAME_SECONDS  # Frame time in seconds

FILTER_LEN = 1000  # Samples
AMPLITUDE = 32767.0  # Template peak (full-scale int16)


# analyze wav file by chunks
def receiver(file_name: str, alphabet: tuple[Tone, ...] = DEFAULT_ALPHABET) -> Figure:
    """Correlate a recording against each SELCAL tone frame by frame.

    Prints a table of per-frame log10 correlation scores, bracketing the
    two strongest tones in each frame, and returns a 3-D surface figure.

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

    frame_len = dsp.frame_samples(sig_rate)
    frames = math.ceil(len(sig_noise) / frame_len)  # no empty trailing frame

    sig_noise = dsp.bandpass(sig_noise, 270, 1700, sig_rate, order=8)

    template = [dsp.tone(t.frequency, frame_len, sig_rate, amp=AMPLITUDE) for t in alphabet]

    # See http://stackoverflow.com/questions/23507217/
    #         python-plotting-2d-data-on-to-3d-axes
    fig = plt.figure()
    ax = fig.add_subplot(111, projection="3d")

    y = np.arange(len(alphabet))
    first, *rest = (t.designator for t in alphabet)
    print(" Index" + f"{first:>6}" + "".join(f"{d:>7}" for d in rest) + "     Avg")

    x = range(0, frames)
    X, Y = np.meshgrid(y, x)
    Z = np.zeros((len(x), len(y)))

    for frame in range(0, frames):
        beg = frame * frame_len
        end = (frame + 1) * frame_len

        corr = np.zeros(len(alphabet))

        for tone in range(0, len(alphabet)):
            corr[tone] = dsp.log_correlation(sig_noise[beg:end], template[tone])
            Z[frame, tone] = corr[tone]

        # The two strongest tones (first one wins ties); silent (-inf) tones never count.
        ranked = np.argsort(-corr, kind="stable")
        strongest = [int(t) for t in ranked if np.isfinite(corr[t])][:2]

        print(f"{frame:6d}: ", end="")
        avg = np.mean(corr)
        for tone in range(0, len(alphabet)):
            if tone in strongest:
                print(f"[{corr[tone]:2.2f}]", end="")
            else:
                if corr[tone] > avg:
                    print(f" {corr[tone]:2.2f} ", end="")
                else:
                    print("   .   ", end="")

        print(f" {avg:2.2f}")

    # Leave silent (-inf) cells out of the surface.
    Z[~np.isfinite(Z)] = np.nan
    ax.plot_surface(X, Y, Z, rstride=1, cstride=1000, color="w", shade=True, lw=0.5)
    # ax.plot_wireframe(X, Y, Z, rstride=1, cstride=1000, lw=.5)

    ax.set_title(file_name)
    ax.set_xlabel("Tone")
    ax.set_ylabel("Frame")
    ax.set_zlabel("Log Correlation")

    ax.set_zlim(10.0, 15.0)
    ax.set_ylim(0, frames)

    ax.view_init(30, -130)

    return fig
