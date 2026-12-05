# Changelog

All notable changes to selcald are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) (while the version is
0.x, minor releases may include breaking changes).

## [Unreleased]

## [0.3.0] - 2026-12-05

This release adds the SELCAL 32 tones (opt-in with `--alphabet 32`; the
analysis tools still default to the original 16) and fixes `spectrum`
attenuating the top of the band. Iterating `selcald.tones.Tone` now yields
32 tones, which is **breaking** for code that relied on 16 (see Changed).

### Added

- SELCAL 32 support (ARINC 714A; ICAO Annex 10, Vol. III, Amendment 91,
  applicable since 3 November 2022): the 16 added tones, designated T–Z and
  1–9, with frequencies from Annex 10 Table 3-1. ([#12])
  - `--alphabet {16,32}` for `analyze`, `receiver`, `spectrum` and `binsize`,
    and an `alphabet` argument for the corresponding functions. The default
    stays 16: with 32 tones, neighbours are only ~5.3 % apart, and `analyze`
    decodes reliably only within about ±4 Hz of the true tone frequencies,
    while 16 tones tolerated at least ±10 Hz in tests (±30 Hz at 11 and
    44 kHz), e.g. SSB mistuning.
  - `selcald.tones.SELCAL16`, `SELCAL32`, `DEFAULT_ALPHABET` (16) and
    `alphabet(size)`; `Tone.designator` ("1".."9" for the numeric tones, whose
    members are named `N1`..`N9`); ICAO names Tango … Zulu and One … Nine;
    `Tone.lookup()` and `Tone.nearest()` take an `alphabet`.
  - `selcald.codes.SelcalCode.parse()` validates a code (four designators, no
    repeats, lowest designator first within each pair), and `code_count()`
    gives 10,920 codes for 16 tones and 215,760 for 32. For a pair mixing an
    original and a SELCAL 32 tone, "lowest" is assumed to mean designator
    order (`BT`, not `TB`); the sources available don't settle this.

### Changed

- **Breaking:** iterating `Tone` yields all 32 tones (in Annex 10 Table 3-1
  order); use `SELCAL16` for the original 16. `Tone.lookup()` accepts any of
  the 32 designators unless given `alphabet=SELCAL16`. The module constant
  `selcald.receiver.TONES` is removed; use `[t.frequency for t in SELCAL16]`.
  ([#12])
- `receiver` generates its column header from the alphabet, and `analyze`'s
  figure height grows with the number of tones (32 panels didn't fit). ([#12])
- `spectrum` uses Welch segments of a fixed duration (about 0.56 s), so the
  plot has the same ~1.8 Hz bin width, and the same per-bin noise floor, at
  every input rate. 48 kHz input previously had 2.3 Hz bins. ([#11])

### Fixed

- `spectrum` attenuated the top of the 270–1700 Hz band. Decimating 11025,
  22050 and 44100 Hz input to 3675 Hz cost a 1557.8 Hz tone (SELCAL 32's
  tone 9) about 5–6 dB and 1650 Hz about 20 dB; decimating 8, 12 and 16 kHz
  input to 4000 Hz cost 1650–1700 Hz up to about 10 dB. Decimated rates are
  now 4410–11025 Hz, and the whole band passes within 0.1 dB. ([#11])

## [0.2.0] - 2026-12-05

This release replaces the per-module scripts with a single `selcald` command,
consolidates the duplicated signal-processing code into a small library, and
hardens input handling. Several changes are **breaking** for code that imported
selcald's modules directly (see Changed and Removed).

### Added

- The `selcald` command (also `python -m selcald`) with subcommands `analyze`,
  `spectrum`, `receiver`, `binsize` and `record`. The plotting commands show
  the figure by default, write it with `--save IMAGE` (format from the
  extension) or skip it with `--no-plot`; input errors print
  `selcald: error: …` and exit 1, usage errors exit 2. ([#4])
- `selcald.tones.Tone`: the 16 SELCAL tones in one table, keyed by letter, with
  ICAO phonetic names (Alfa … Sierra), `Tone.lookup()` by letter or name
  (accepting Alpha/Juliet/Juliette) and `Tone.nearest()` to classify a measured
  frequency within a tolerance (default ±2 %). ([#2])
- `selcald.dsp`: shared helpers used by the tools — `tone()`, `bandpass()`,
  `decimate()`, `pink_noise()`, `read_wav()`, `log_correlation()`. ([#3], [#4],
  [#8])
- `analyze`, `receiver` and `spectrum` accept 8000, 12000 and 16000 Hz
  recordings, in addition to 11025, 22050, 44100 and 48000 Hz. Recordings made
  with `selcald record` (16 kHz) or a KiwiSDR (12 kHz) can now be analysed
  directly. ([#8])
- Development tooling: ruff (lint and format), mypy `--strict`, pre-commit
  hooks, nox sessions and GitHub Actions CI on Python 3.11–3.14 (Linux and
  macOS, plus the lowest supported dependency versions), all runnable locally
  with `uv run --locked nox`; see CONTRIBUTING.md. ([#5], [#6])
- CONTRIBUTING.md and this changelog. ([#6], [#8])

### Changed

- **Breaking:** `analyze()`, `receiver()` and `spectrum()` return their
  matplotlib `Figure` instead of showing it, and raise exceptions instead of
  printing an error and returning `None`: `OSError` for unreadable files and
  `selcald.dsp.InputError` (`BadWavFile`, `UnsupportedSampleRate`) for input
  that can't be analysed. ([#4])
- **Breaking:** run the tools with `selcald <command>` instead of
  `python -m selcald.analyze` and similar; live capture is `selcald record`
  (replacing `selcald.stream.main()`). ([#4])
- Input must be a mono WAV file of at least one 100 ms frame; stereo,
  non-WAV, too-short files and files with NaN or infinite samples are rejected
  with a clear message. ([#4], [#8])
- The band-pass filter uses second-order sections, which stay stable at
  44.1/48 kHz; results at the rates the tools filter at change by at most
  7.5e-7 in the log10 scores. ([#3])
- `receiver` brackets the two highest-scoring tones in every frame. Previously,
  in a frame where fewer than two scores were positive it silently repeated
  the previous frame's brackets (or crashed). ([#8])
- `binsize.SelcalParams.search_err()` returns the (size, error) pairs it finds
  as well as printing them. ([#4])
- Runtime dependencies are now just numpy, scipy and matplotlib. ([#2], [#3])
- The README describes what selcald does today, with installation, usage,
  development and corrected references. ([#7])

### Removed

- **Breaking:** `selcald.alphabet.Alphabet` and `selcald.binsize.Tones`; use
  `selcald.tones.Tone` (`Tone.lookup(name).frequency`, `Tone.nearest(freq)`).
  ([#2])
- **Breaking:** the exploration scripts `correlate`, `match_frequency` and
  `match_response` are no longer part of the package; they are in `examples/`
  in the source tree. ([#4])
- The bidict and pandas dependencies. ([#2], [#3])
- The unused Bitbucket Pipelines configuration. ([#6])

### Fixed

- `analyze` (and the example scripts) ended with `fig.show()`, so their plots
  never appeared when run outside an interactive IPython session. ([#4])
- `binsize.SelcalParams.search_err()` raised `NameError` unless `binsize.py`
  was run as a script. ([#4])
- `binsize.Tones.tone()` always returned `None`. ([#2])
- `analyze` and `receiver` crashed with `ValueError: math domain error` on
  digitally silent input. Tones with no correlation at all now score `-inf`;
  for a fully silent recording no tones are bracketed and the silent cells are
  left out of `receiver`'s 3-D plot. ([#8])
- `receiver` crashed with `ValueError: math domain error` when the recording
  length was an exact multiple of the 100 ms frame (an empty final frame).
  ([#8])
- `receiver` crashed with `UnboundLocalError` when every score in a frame was
  zero or negative (very quiet floating-point audio). ([#8])

## [0.1.0] - 2026-12-04

First tagged release.

- Packaging with `pyproject.toml` (hatchling and hatch-vcs, managed with uv)
  and a `src/` layout, replacing `setup.py`, `setup.cfg` and the Python 2.7
  conda environment.
- Relicensed under BSD-3-Clause, with SPDX headers.
- Runtime fixes for Python 3.11+, NumPy 2 and pandas 3: the tone synthesisers,
  `stream.py` and `correlate.py` crashed on current versions.
- A pytest suite.

[Unreleased]: https://github.com/techn0mad/selcald/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/techn0mad/selcald/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/techn0mad/selcald/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/techn0mad/selcald/releases/tag/v0.1.0
[#2]: https://github.com/techn0mad/selcald/pull/2
[#3]: https://github.com/techn0mad/selcald/pull/3
[#4]: https://github.com/techn0mad/selcald/pull/4
[#5]: https://github.com/techn0mad/selcald/pull/5
[#6]: https://github.com/techn0mad/selcald/pull/6
[#7]: https://github.com/techn0mad/selcald/pull/7
[#8]: https://github.com/techn0mad/selcald/pull/8
[#11]: https://github.com/techn0mad/selcald/pull/11
[#12]: https://github.com/techn0mad/selcald/pull/12
