# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""The `selcald` command line."""

import subprocess
import sys
from importlib.metadata import entry_points
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from scipy.io import wavfile

from selcald.cli import main

pytestmark = pytest.mark.filterwarnings(
    "ignore:Chunk \\(non-data\\) not understood:scipy.io.wavfile.WavFileWarning",
    "ignore:The set_tight_layout function:PendingDeprecationWarning",
)

PLOT_TOOLS = ["analyze", "spectrum", "receiver"]


@pytest.fixture
def show_calls(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    calls: list[int] = []
    monkeypatch.setattr(plt, "show", lambda *a, **k: calls.append(1))
    return calls


def test_help_lists_subcommands(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    for cmd in [*PLOT_TOOLS, "binsize", "record"]:
        assert cmd in out


def test_no_subcommand_is_a_usage_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_save_writes_image_without_showing(tool: str, sample_wav_11k: Path, tmp_path: Path,
                                           show_calls: list[int]) -> None:
    image = tmp_path / f"{tool}.png"
    assert main([tool, str(sample_wav_11k), "--save", str(image)]) == 0
    assert image.stat().st_size > 1000
    assert image.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert show_calls == []


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_no_plot_prints_results_only(tool: str, sample_wav_11k: Path, tmp_path: Path,
                                     show_calls: list[int], monkeypatch: pytest.MonkeyPatch,
                                     capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(tmp_path)
    assert main([tool, str(sample_wav_11k), "--no-plot"]) == 0
    assert show_calls == []
    assert list(tmp_path.iterdir()) == []
    assert "length after decimation" in capsys.readouterr().out


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_default_shows_plot(tool: str, sample_wav_11k: Path, show_calls: list[int]) -> None:
    assert main([tool, str(sample_wav_11k)]) == 0
    assert show_calls == [1]


def test_analyze_prints_tone_scores(sample_wav_11k: Path, capsys: pytest.CaptureFixture[str]) -> None:
    main(["analyze", str(sample_wav_11k), "--no-plot"])
    out = capsys.readouterr().out
    assert "\nA: " in out and "\nS: " in out


def test_save_and_no_plot_are_exclusive(sample_wav_11k: Path, tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["analyze", str(sample_wav_11k), "--no-plot", "--save", str(tmp_path / "x.png")])
    assert exc.value.code == 2


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_missing_file_exits_1(tool: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    missing = tmp_path / "nope.wav"
    assert main([tool, str(missing), "--no-plot"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("selcald: error:") and "nope.wav" in err


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_unsupported_rate_exits_1(tool: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    wav = tmp_path / "8k.wav"
    wavfile.write(wav, 8000, np.zeros(8000, dtype=np.int16))
    assert main([tool, str(wav), "--no-plot"]) == 1
    assert "Sample rate 8000 not supported." in capsys.readouterr().err


def test_binsize_default_rates(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["binsize"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("rate:  44100  size  4580  time ")
    assert "=== Rate:  44100  size :  4580" in out
    assert "=== Rate:  4000  size :  361" in out


def test_binsize_selected_rate(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["binsize", "--rate", "8000"]) == 0
    out = capsys.readouterr().out
    rates = {line.split()[1] for line in out.splitlines() if line.startswith("rate:")}
    assert rates == {"8000"}
    assert "=== Rate:  8000  size :  831" in out


def test_console_script_is_registered() -> None:
    (ep,) = entry_points(group="console_scripts", name="selcald")
    assert ep.value == "selcald.cli:main"


def test_python_dash_m_selcald() -> None:
    result = subprocess.run([sys.executable, "-m", "selcald", "--help"],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert "analyze" in result.stdout
