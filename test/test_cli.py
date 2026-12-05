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
def test_save_writes_image_without_showing(
    tool: str, sample_wav_11k: Path, tmp_path: Path, show_calls: list[int]
) -> None:
    image = tmp_path / f"{tool}.png"
    assert main([tool, str(sample_wav_11k), "--save", str(image)]) == 0
    assert image.stat().st_size > 1000
    assert image.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert show_calls == []


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_no_plot_prints_results_only(
    tool: str,
    sample_wav_11k: Path,
    tmp_path: Path,
    show_calls: list[int],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main([tool, str(sample_wav_11k), "--no-plot"]) == 0
    assert show_calls == []
    assert list(tmp_path.iterdir()) == []
    assert "length after decimation" in capsys.readouterr().out


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_default_shows_plot(tool: str, sample_wav_11k: Path, show_calls: list[int]) -> None:
    assert main([tool, str(sample_wav_11k)]) == 0
    assert show_calls == [1]


def test_analyze_prints_tone_scores(
    sample_wav_11k: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    main(["analyze", str(sample_wav_11k), "--no-plot"])
    out = capsys.readouterr().out
    assert "\nA: " in out and "\nS: " in out


def test_save_and_no_plot_are_exclusive(sample_wav_11k: Path, tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["analyze", str(sample_wav_11k), "--no-plot", "--save", str(tmp_path / "x.png")])
    assert exc.value.code == 2


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_missing_file_exits_1(
    tool: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.wav"
    assert main([tool, str(missing), "--no-plot"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("selcald: error:") and "nope.wav" in err


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_unsupported_rate_exits_1(
    tool: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    wav = tmp_path / "12345hz.wav"
    wavfile.write(wav, 12345, np.zeros(12345, dtype=np.int16))
    assert main([tool, str(wav), "--no-plot"]) == 1
    assert "Sample rate 12345 not supported." in capsys.readouterr().err


def test_binsize_default_rates(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["binsize", "--alphabet", "16"]) == 0  # recorded 16-tone results
    out = capsys.readouterr().out
    assert out.startswith("rate:  44100  size  4580  time ")
    assert "=== Rate:  44100  size :  4580" in out
    assert "=== Rate:  4000  size :  361" in out


def test_binsize_selected_rate(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["binsize", "--rate", "8000", "--alphabet", "16"]) == 0
    out = capsys.readouterr().out
    rates = {line.split()[1] for line in out.splitlines() if line.startswith("rate:")}
    assert rates == {"8000"}
    assert "=== Rate:  8000  size :  831" in out


def test_console_script_is_registered() -> None:
    (ep,) = entry_points(group="console_scripts", name="selcald")
    assert ep.value == "selcald.cli:main"


def test_python_dash_m_selcald() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "selcald", "--help"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0
    assert "analyze" in result.stdout


def _stereo(tmp_path: Path, rate: int) -> Path:
    wav = tmp_path / "stereo.wav"
    wavfile.write(wav, rate, np.zeros((rate, 2), dtype=np.int16))
    return wav


@pytest.mark.parametrize("tool", PLOT_TOOLS)
@pytest.mark.parametrize("rate", [11025, 44100])
def test_stereo_input_exits_1_with_clear_message(
    tool: str, rate: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([tool, str(_stereo(tmp_path, rate)), "--no-plot"]) == 1
    assert "expected a mono WAV, got 2 channels" in capsys.readouterr().err


@pytest.mark.parametrize("tool", PLOT_TOOLS)
def test_non_wav_input_exits_1(
    tool: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    junk = tmp_path / "junk.wav"
    junk.write_text("hello, not audio")
    assert main([tool, str(junk), "--no-plot"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("selcald: error:") and "junk.wav" in err


def test_internal_errors_are_not_hidden(
    sample_wav_11k: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import selcald.analyze

    def bug(file_name: str, **kwargs: object) -> None:
        raise ValueError("internal bug")

    monkeypatch.setattr(selcald.analyze, "analyze", bug)
    with pytest.raises(ValueError, match="internal bug"):
        main(["analyze", str(sample_wav_11k), "--no-plot"])


def test_spectrum_help_shows_percent_sign(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["spectrum", "--help"])
    out = capsys.readouterr().out
    assert "+/-2% band" in out and "%%" not in out


@pytest.mark.parametrize("name", ["plot.xyz", "plot"])
def test_save_rejects_unknown_or_missing_extension_before_analysis(
    name: str, sample_wav_11k: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["analyze", str(sample_wav_11k), "--save", str(tmp_path / name)])
    assert exc.value.code == 2
    out, err = capsys.readouterr()
    assert out == ""  # analysis never ran
    assert "png" in err and "svg" in err  # lists supported formats
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("rate", ["0", "-5", "30"])
def test_binsize_rejects_rates_below_40(rate: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["binsize", "--rate", rate])
    assert exc.value.code == 2
    assert ">= 40" in capsys.readouterr().err


def test_main_leaves_matplotlib_backend_alone(sample_wav_11k: Path, tmp_path: Path) -> None:
    plt.switch_backend("pdf")
    main(["analyze", str(sample_wav_11k), "--save", str(tmp_path / "x.png")])
    assert plt.get_backend() == "pdf"


def test_figure_closed_even_if_save_fails(
    sample_wav_11k: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from matplotlib.figure import Figure

    def fail(*args: object, **kwargs: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(Figure, "savefig", fail)
    plt.close("all")
    assert main(["analyze", str(sample_wav_11k), "--save", str(tmp_path / "x.png")]) == 1
    assert plt.get_fignums() == []


def test_wav_chunk_warning_is_not_shown(sample_wav_11k: Path) -> None:
    import warnings

    from scipy.io.wavfile import WavFileWarning

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        main(["analyze", str(sample_wav_11k), "--no-plot"])
    assert not [w for w in caught if issubclass(w.category, WavFileWarning)]


def test_importing_dunder_main_does_not_run_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    import importlib

    monkeypatch.delitem(sys.modules, "selcald.__main__", raising=False)
    monkeypatch.setattr(sys, "argv", ["selcald"])  # would be a usage error if run
    importlib.import_module("selcald.__main__")
    sys.modules.pop("selcald.__main__", None)


# --- --alphabet ---------------------------------------------------------------


def _scores(out: str) -> list[str]:
    return [line.split(":")[0] for line in out.splitlines() if line[1:3] == ": "]


def test_analyze_defaults_to_the_original_16_tones(
    sample_wav_11k: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["analyze", str(sample_wav_11k), "--no-plot"]) == 0
    assert "".join(_scores(capsys.readouterr().out)) == "ABCDEFGHJKLMPQRS"


def test_alphabet_32_adds_the_selcal32_tones(
    sample_wav_11k: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["analyze", str(sample_wav_11k), "--no-plot", "--alphabet", "32"]) == 0
    assert "".join(_scores(capsys.readouterr().out)) == "ABCDEFGHJKLMPQRSTUVWXYZ123456789"


@pytest.mark.parametrize("tool", PLOT_TOOLS)
@pytest.mark.parametrize("size", ["16", "32"])
def test_every_plot_tool_accepts_alphabet(tool: str, size: str, sample_wav_11k: Path) -> None:
    assert main([tool, str(sample_wav_11k), "--no-plot", "--alphabet", size]) == 0


def test_binsize_accepts_alphabet(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["binsize", "--rate", "8000", "--alphabet", "32"]) == 0
    tones_listed = [
        line for line in capsys.readouterr().out.splitlines() if line.startswith("Tone: ")
    ]
    assert len(tones_listed) == 32


@pytest.mark.parametrize("size", ["12", "64", "x"])
def test_alphabet_rejects_other_sizes(size: str, sample_wav_11k: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["analyze", str(sample_wav_11k), "--alphabet", size])
    assert exc.value.code == 2


def test_binsize_defaults_to_the_original_16_tones(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["binsize", "--rate", "8000"]) == 0
    tones_listed = [
        line for line in capsys.readouterr().out.splitlines() if line.startswith("Tone: ")
    ]
    assert len(tones_listed) == 16
