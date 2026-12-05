# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
import pytest

from selcald.binsize import SelcalParams
from selcald.tones import DEFAULT_ALPHABET, SELCAL16


def test_uses_shared_tone_table() -> None:
    assert SelcalParams(44100).selcal_tones == [t.frequency for t in DEFAULT_ALPHABET]
    assert SelcalParams(44100, SELCAL16).selcal_tones == [t.frequency for t in SELCAL16]


# Results recorded in binsize.py's __main__ block.
@pytest.mark.parametrize(
    "rate, size, error",
    [
        (44100, 4580, -3.60366543025),
        (32000, 3553, -3.36174781256),
        (16000, 1662, -2.49558719312),
        (4000, 361, -1.53481794027),
    ],
)
def test_calc_bin_error_matches_recorded_results(rate: int, size: int, error: float) -> None:
    # Recorded for the original 16 tones.
    assert SelcalParams(rate, SELCAL16).calc_bin_error(size) == pytest.approx(error, abs=1e-9)


def test_search_err_works_as_a_library_call(capsys: pytest.CaptureFixture[str]) -> None:
    # Used to read module globals `params` and `rate` that only exist under __main__.
    results = SelcalParams(44100, SELCAL16).search_err(int(44100 / 9))
    size, error = results[0]
    assert size == 4580 and error == pytest.approx(-3.60366543025, abs=1e-9)
    assert [s for s, _ in results] == sorted((s for s, _ in results), reverse=True)
    first = capsys.readouterr().out.splitlines()[0]
    assert first.startswith("rate:  44100  size  4580  time ")


def test_tone_step_is_each_tones_own_step_in_designator_order() -> None:
    import math

    from selcald.tones import SELCAL32

    params = SelcalParams(44100, SELCAL32)
    for i, tone in enumerate(SELCAL32):
        n = round(math.log10(tone.frequency / 100) / 0.0225) + 1
        own = 10 ** (2 + n * 0.0225) - 10 ** (2 + (n - 1) * 0.0225)
        assert params.tone_step[i] == pytest.approx(own), tone


def test_subset_of_the_original_tones_keeps_their_spacing() -> None:
    assert SelcalParams(44100, SELCAL16[:8]).log_tone_step == 0.045


def test_tone_step_unchanged_for_selcal16() -> None:
    params = SelcalParams(44100, SELCAL16)
    expected = {
        i: 10 ** (2 + n * 0.045) - 10 ** (2 + (n - 1) * 0.045) for i, n in enumerate(range(12, 28))
    }
    assert params.tone_step == pytest.approx(expected)
