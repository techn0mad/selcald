# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Shared pytest fixtures."""

from collections.abc import Iterator
from pathlib import Path

import pytest

TEST_DIR = Path(__file__).parent


@pytest.fixture
def sample_wav() -> Path:
    """A short 44.1 kHz mono SELCAL recording."""
    return TEST_DIR / "xxxx1.wav"


@pytest.fixture
def sample_wav_11k() -> Path:
    """An 11.025 kHz mono SELCAL recording, code AB-CD (no decimation in analyze/receiver)."""
    return TEST_DIR / "live" / "abcd1.wav"


@pytest.fixture(autouse=True)
def _headless_matplotlib(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Never open GUI windows during tests; close figures even if a test fails."""
    monkeypatch.setenv("MPLBACKEND", "Agg")
    import matplotlib

    matplotlib.use("Agg", force=True)
    yield
    import matplotlib.pyplot as plt

    plt.close("all")
