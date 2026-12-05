# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""stream.py: live capture, exercised with a fake PyAudio."""

import importlib
import sys
import types
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

SAMPLES = np.array([0, 1, -1, 32767, -32768, 1234], dtype=np.int16)


class FakeStream:
    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = iter(chunks)
        self.closed = False
        self.stopped = False

    def read(self, n: int) -> bytes:
        return next(self._chunks)

    def stop_stream(self) -> None:
        self.stopped = True

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def fake_pyaudio(monkeypatch: pytest.MonkeyPatch) -> types.SimpleNamespace:
    state = types.SimpleNamespace(stream=None, terminated=False, open_kwargs=None)

    class PyAudio:
        def open(self, *, rate: int, frames_per_buffer: int, **kwargs: object) -> FakeStream:
            state.open_kwargs = {"rate": rate, "frames_per_buffer": frames_per_buffer, **kwargs}
            n_chunks = int(rate / frames_per_buffer * 0.1)
            stream = FakeStream([SAMPLES.tobytes()] * n_chunks)
            state.stream = stream
            return stream

        def terminate(self) -> None:
            state.terminated = True

    module = types.ModuleType("pyaudio")
    module.PyAudio = PyAudio  # type: ignore[attr-defined]
    module.paInt16 = 8  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "pyaudio", module)
    return state


def test_import_does_not_touch_audio(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "pyaudio", None)  # any import attempt fails
    saved = sys.modules.pop("selcald.stream", None)
    try:
        importlib.import_module("selcald.stream")
    finally:
        sys.modules.pop("selcald.stream", None)
        if saved is not None:
            sys.modules["selcald.stream"] = saved


def test_chunks_to_array_decodes_int16() -> None:
    from selcald.stream import chunks_to_array

    out = chunks_to_array([SAMPLES.tobytes(), SAMPLES[:2].tobytes()])
    assert out.dtype == np.int16
    np.testing.assert_array_equal(out, np.concatenate([SAMPLES, SAMPLES[:2]]))


def test_chunks_to_array_empty() -> None:
    from selcald.stream import chunks_to_array

    out = chunks_to_array([])
    assert out.dtype == np.int16 and out.shape == (0,)


def test_record_command_writes_wav(fake_pyaudio: types.SimpleNamespace, tmp_path: Path) -> None:
    from selcald.cli import main
    from selcald.stream import CHUNKSIZE, RATE

    out = tmp_path / "capture.wav"
    assert main(["record", str(out), "--seconds", "0.1"]) == 0

    rate, data = wavfile.read(out)
    n_chunks = int(RATE / CHUNKSIZE * 0.1)
    assert rate == RATE
    np.testing.assert_array_equal(data, np.tile(SAMPLES, n_chunks))
    assert fake_pyaudio.open_kwargs["input"] is True
    assert fake_pyaudio.stream.stopped and fake_pyaudio.stream.closed
    assert fake_pyaudio.terminated


def test_record_without_pyaudio_explains(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from selcald.cli import main

    monkeypatch.setitem(sys.modules, "pyaudio", None)
    assert main(["record", str(tmp_path / "x.wav")]) == 2
    assert "selcald[audio]" in capsys.readouterr().err
    assert not (tmp_path / "x.wav").exists()


def test_stream_closed_even_if_stop_fails(fake_pyaudio: types.SimpleNamespace) -> None:
    from selcald.stream import record

    def boom() -> None:
        raise OSError("stop failed")

    original_open = sys.modules["pyaudio"].PyAudio.open

    def open_with_failing_stop(self: object, **kwargs: object) -> FakeStream:
        stream: FakeStream = original_open(self, **kwargs)
        stream.stop_stream = boom  # type: ignore[method-assign]
        return stream

    sys.modules["pyaudio"].PyAudio.open = open_with_failing_stop
    with pytest.raises(OSError, match="stop failed"):
        record(seconds=0.1)
    assert fake_pyaudio.stream.closed
    assert fake_pyaudio.terminated


@pytest.mark.parametrize("seconds", ["0", "-1"])
def test_nonpositive_seconds_rejected(seconds: str, tmp_path: Path) -> None:
    from selcald.cli import main

    with pytest.raises(SystemExit) as exc:
        main(["record", str(tmp_path / "x.wav"), "--seconds", seconds])
    assert exc.value.code == 2
    assert not (tmp_path / "x.wav").exists()


def test_broken_pyaudio_install_is_not_reported_as_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import selcald.stream as stream
    from selcald.cli import main

    def broken(**kwargs: object) -> None:
        raise ImportError("dlopen(libportaudio.dylib): image not found")

    monkeypatch.setattr(stream, "record", broken)
    with pytest.raises(ImportError, match="libportaudio"):
        main(["record", str(tmp_path / "x.wav")])
