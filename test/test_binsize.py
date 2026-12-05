# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
import pytest

from selcald.binsize import SelcalParams
from selcald.tones import Tone


def test_uses_shared_tone_table() -> None:
    assert SelcalParams(44100).selcal_tones == [t.frequency for t in Tone]


# Results recorded in binsize.py's __main__ block.
@pytest.mark.parametrize("rate, size, error", [
    (44100, 4580, -3.60366543025),
    (32000, 3553, -3.36174781256),
    (16000, 1662, -2.49558719312),
    (4000, 361, -1.53481794027),
])
def test_calc_bin_error_matches_recorded_results(rate: int, size: int, error: float) -> None:
    assert SelcalParams(rate).calc_bin_error(size) == pytest.approx(error, abs=1e-9)
