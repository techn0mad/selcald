# Changelog

All notable changes to selcald are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) (while the version is
0.x, minor releases may include breaking changes).

## [Unreleased]

### Added

- `analyze`, `receiver` and `spectrum` accept 8000 Hz and 16000 Hz recordings,
  in addition to 11025, 22050, 44100 and 48000 Hz. Recordings made with
  `selcald record` (16 kHz) can now be analysed directly.
- `selcald.dsp.log_correlation()`: the log10 correlation score used by
  `analyze` and `receiver`, returning `-inf` when there is no correlation.
- `selcald.dsp.MIN_SECONDS`: the shortest recording the tools accept (0.1 s).

### Changed

- Digitally silent input is analysed instead of failing: every tone scores
  `-inf`, `receiver` brackets no tones in silent frames, and silent cells are
  left out of its 3-D plot.
- Recordings shorter than 0.1 s (one `receiver` frame), including empty files,
  are rejected with `selcald: error: …: recording too short (N samples, T s);
  need at least 0.1 s` and exit status 1, instead of failing inside SciPy with
  a traceback.

### Fixed

- `analyze` and `receiver` crashed with `ValueError: math domain error` on
  digitally silent input.
- `receiver` crashed with `ValueError: math domain error` when the recording
  length was an exact multiple of the 100 ms frame (an empty final frame).
- `receiver` crashed with `UnboundLocalError` when every score in a frame was
  zero or negative (very quiet floating-point audio).

[Unreleased]: https://github.com/techn0mad/selcald/compare/v0.1.0...HEAD
