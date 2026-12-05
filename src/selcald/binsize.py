# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

"""
Calculate the optimum bin sizes to fit the selcal tone assignments

"""

import math
from collections.abc import Iterable

from selcald.tones import DEFAULT_ALPHABET, SELCAL16, Tone


class SelcalParams:
    """
    Contains the specifications and parameters for a set (alphabet) of
    selcal tones. The specified frequencies,
    tolerances, and associated DFT bins are attributes.

    """

    def __init__(self, samplerate: int, alphabet: tuple[Tone, ...] = DEFAULT_ALPHABET) -> None:
        self.rate = samplerate
        self.samplerate = samplerate * 1.0
        self.selcal_tones = [tone.frequency for tone in alphabet]
        # Annex 10: the original tones are spaced by 10**0.045; with any SELCAL 32
        # tone in the set, the grid is the 32-tone one, 10**0.0225.
        self.log_tone_step = 0.045 if set(alphabet) <= set(SELCAL16) else 0.0225
        self.log_tone_tolerance = 0.0015
        self.tone_lower: dict[int, float] = {}
        self.tone_upper: dict[int, float] = {}
        self.tone_step: dict[int, float] = {}
        self.tone_window: dict[int, float] = {}
        self.bin_center: dict[int, float] = {}
        self.bin_error: dict[int, float] = {}

        for tone in range(len(self.selcal_tones)):
            self.tone_lower[tone] = self.selcal_tones[tone] * (1 - self.log_tone_tolerance)
            self.tone_upper[tone] = self.selcal_tones[tone] * (1 + self.log_tone_tolerance)
            self.tone_window[tone] = self.tone_upper[tone] - self.tone_lower[tone]

        # Tone N sits at 10**(2 + (N-1) * step) (A, 312.6 Hz, is N = 12 on the
        # 16-tone grid and N = 23 on the 32-tone one). tone_step is indexed like
        # selcal_tones, i.e. in the alphabet's (designator) order.
        for index, frequency in enumerate(self.selcal_tones):
            n = round(math.log10(frequency / 100) / self.log_tone_step) + 1
            lower = math.pow(10, (2.0 + ((n - 1) * self.log_tone_step)))
            upper = math.pow(10, (2.0 + (n * self.log_tone_step)))
            self.tone_step[index] = upper - lower

    def calc_bin_error(self, binsize: int) -> float:
        """
        For a given sample block size, calculate the freqency error between
        the derived DFT frequency bins and the selcal tones. Return an
        arbitrary score for the net frequency error across all of the selcal
        tones. Currently, this is set to a log10 value, so more negative
        scores are better.
        """
        self.samplesize = binsize
        self.binsize = self.samplerate / self.samplesize
        self.bintime = self.samplesize / self.samplerate
        avg_err = 0.0
        for tone in range(len(self.selcal_tones)):
            self.bin_center[tone] = (
                (1.0 * int(self.selcal_tones[tone] / self.binsize)) + 0.5
            ) * self.binsize
            bin_err = abs(self.selcal_tones[tone] - self.bin_center[tone])
            self.bin_error[tone] = bin_err
            if bin_err > 0:
                avg_err = avg_err + math.log10(bin_err)
        return avg_err

    def print_bin_error(self, samplerate: int, samplesize: int) -> None:
        """
        Given a sample rate and size, print out the frequency error for
        each DFT bin versus the selcal tone frequency.

        """
        binsize = samplerate / samplesize
        print(
            "=== Rate: ",
            samplerate,
            " size : ",
            samplesize,
            " time: ",
            samplesize * 1.0 / samplerate,
            " ===",
        )
        for tone in range(len(self.selcal_tones)):
            self.bin_center[tone] = ((1.0 * int(self.selcal_tones[tone] / binsize)) + 0.5) * binsize
            bin_err = self.selcal_tones[tone] - self.bin_center[tone]
            print(
                "Tone: ",
                tone,
                " freq: ",
                self.selcal_tones[tone],
                " bin: ",
                self.bin_center[tone],
                " err: ",
                bin_err,
                " tol: ",
                self.selcal_tones[tone] * self.log_tone_tolerance,
            )
        print()

    def search_err(self, upper_bound: int) -> list[tuple[int, float]]:
        """
        Repeatedly find the sample size with the lowest bin error between
        a lower bound (samplerate / 40) and the previous best size,
        starting below ``upper_bound``, printing each result.

        Returns:
            The (size, error) pairs found, from largest size to smallest.
        """
        results = []
        lower_bound = int(self.samplerate / 40)
        while upper_bound > lower_bound:
            min_err = 10000.0
            min_size = upper_bound
            for size in range(lower_bound, upper_bound):
                err = self.calc_bin_error(size)
                if err < min_err:
                    min_err = err
                    min_size = size

            print(
                "rate: ",
                self.rate,
                " size ",
                min_size,
                " time ",
                (min_size * 1.0 / self.rate),
                " error ",
                min_err,
            )
            results.append((min_size, min_err))
            upper_bound = min_size
        return results


DEFAULT_RATES = (44100, 32000, 22050, 16000, 11025, 8000, 4000)


def report(
    rates: Iterable[int] = DEFAULT_RATES, alphabet: tuple[Tone, ...] = DEFAULT_ALPHABET
) -> None:
    """Search each sample rate for low-error block sizes, then print the
    per-tone bin error for the best block size found at each rate."""
    best = []
    for rate in rates:
        params = SelcalParams(rate, alphabet)
        results = params.search_err(int(rate / 9))
        print()
        if results:
            best.append((params, rate, results[0][0]))
    for params, rate, size in best:
        params.print_bin_error(rate, size)
