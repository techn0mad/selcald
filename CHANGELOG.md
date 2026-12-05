# Changelog

All notable changes to selcald are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) (while the version is
0.x, minor releases may include breaking changes).

## [Unreleased]

### Added

- `analyze`, `receiver` and `spectrum` accept 8000, 12000 and 16000 Hz
  recordings, in addition to 11025, 22050, 44100 and 48000 Hz. Recordings made
  with `selcald record` (16 kHz) or a KiwiSDR (12 kHz) can now be analysed
  directly.

### Changed

- Recordings shorter than one 100 ms receiver frame (`int(0.1 × rate)`
  samples), including empty files, are rejected with `selcald: error: …:
  recording too short (N samples); need at least M samples (0.1 s at R Hz)`
  and exit status 1, instead of failing inside SciPy with a traceback.
- Floating-point WAV files containing NaN or infinite samples are rejected
  (`… contains NaN or infinite samples`, exit status 1) instead of producing
  meaningless scores.
- `receiver` brackets the two highest-scoring tones in every frame. Previously,
  in a frame where fewer than two scores were positive it silently repeated the
  previous frame's brackets (or crashed, see below).

### Fixed

- `analyze` and `receiver` crashed with `ValueError: math domain error` on
  digitally silent input. Tones with no correlation at all now score `-inf`;
  for a fully silent recording no tones are bracketed and the silent cells are
  left out of `receiver`'s 3-D plot.
- `receiver` crashed with `ValueError: math domain error` when the recording
  length was an exact multiple of the 100 ms frame (an empty final frame).
- `receiver` crashed with `UnboundLocalError` when every score in a frame was
  zero or negative (very quiet floating-point audio).

[Unreleased]: https://github.com/techn0mad/selcald/compare/v0.1.0...HEAD
