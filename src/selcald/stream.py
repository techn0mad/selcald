# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause

"""Record a short clip from the default audio input to a WAV file.

Inspired by http://stackoverflow.com/questions/24974032/reading-realtime
-audio-data-into-numpy-array.

Requires the optional ``audio`` extra: ``pip install 'selcald[audio]'``.
"""

import argparse
import sys
from collections.abc import Iterable, Sequence

import numpy as np
import numpy.typing as npt
from scipy.io import wavfile

RATE = 16000
RECORD_SECONDS = 2.5
CHUNKSIZE = 1024


def chunks_to_array(chunks: Iterable[bytes]) -> npt.NDArray[np.int16]:
    """Join raw little-endian int16 PCM chunks into one 1-D array."""
    arrays = [np.frombuffer(chunk, dtype=np.int16) for chunk in chunks]
    if not arrays:
        return np.zeros(0, dtype=np.int16)
    return np.concatenate(arrays)


def record(seconds: float = RECORD_SECONDS, rate: int = RATE,
           chunksize: int = CHUNKSIZE) -> npt.NDArray[np.int16]:
    """Capture mono int16 audio from the default input device."""
    import pyaudio  # optional dependency; imported only when recording

    p = pyaudio.PyAudio()
    try:
        stream = p.open(format=pyaudio.paInt16,
                        channels=1,
                        rate=rate,
                        input=True,
                        frames_per_buffer=chunksize)
        try:
            chunks = [stream.read(chunksize)
                      for _ in range(int(rate / chunksize * seconds))]
        finally:
            stream.stop_stream()
            stream.close()
    finally:
        p.terminate()

    return chunks_to_array(chunks)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Record a short clip from the default audio input to a WAV file.")
    parser.add_argument("output", nargs="?", default="out.wav",
                        help="WAV file to write (default: %(default)s)")
    parser.add_argument("--seconds", type=float, default=RECORD_SECONDS,
                        help="recording length (default: %(default)s)")
    args = parser.parse_args(argv)

    try:
        data = record(seconds=args.seconds)
    except ImportError:
        print("Live capture needs PyAudio: pip install 'selcald[audio]'",
              file=sys.stderr)
        return 2

    wavfile.write(args.output, RATE, data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
