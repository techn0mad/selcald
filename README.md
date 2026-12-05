# selcald

[![CI](https://github.com/techn0mad/selcald/actions/workflows/ci.yml/badge.svg)](https://github.com/techn0mad/selcald/actions/workflows/ci.yml)
[![License: BSD-3-Clause](https://img.shields.io/badge/license-BSD--3--Clause-blue.svg)](LICENSE)
![Python 3.11–3.14](https://img.shields.io/badge/python-3.11%E2%80%933.14-blue.svg)

Tools for detecting and analysing [SELCAL](https://en.wikipedia.org/wiki/SELCAL)
(selective calling) tones in HF aviation radio recordings.

![Receiver plot for SELCAL FSEK](doc/fsek.png "selcald receiver plot for fsek.wav")

*`selcald receiver` plot for `fsek.wav`: log correlation for each tone
(0 = A … 15 = S) in each 100 ms frame. The ridges are the two tone pairs of
the code, one after the other.*

`selcald` cross-correlates a recording against each SELCAL tone (matched
filtering) and scores how strongly each tone is present, over the whole file
(`analyze`) or per 100 ms frame (`receiver`). It knows both the original 16
tones and the 32 of SELCAL 32 (ICAO Annex 10 Amendment 91, applicable since
3 November 2022; see [Choosing the alphabet](#choosing-the-alphabet)). Today it
works offline on WAV files; the long-term goal is a lightweight Linux/BSD
daemon that monitors live audio and emits a timestamp and the SELCAL code
whenever a call is received.

> **Status:** pre-alpha. The analysis tools print per-tone correlation scores
> and plots that you read to identify a code; automatic decoding into a
> four-letter code is not implemented yet.

## Installation

Requires Python 3.11 or newer. selcald isn't on PyPI yet; install a release
from GitHub, for example as a standalone command with
[uv](https://docs.astral.sh/uv/):

```sh
uv tool install git+https://github.com/techn0mad/selcald@v0.3.0
```

or into an existing environment with pip:

```sh
pip install git+https://github.com/techn0mad/selcald@v0.3.0
```

Releases are listed on the
[releases page](https://github.com/techn0mad/selcald/releases) and in
[CHANGELOG.md](CHANGELOG.md). Drop the `@v0.3.0` to install the latest
development version from `main` instead.

`selcald record` (live capture) needs the optional `audio` extra. Its PyAudio
dependency is compiled during installation, so you also need a C compiler and
the PortAudio library (`brew install portaudio` on macOS;
`apt install portaudio19-dev python3-dev` on Debian/Ubuntu):

```sh
uv tool install "selcald[audio] @ git+https://github.com/techn0mad/selcald@v0.3.0"
# or: pip install "selcald[audio] @ git+https://github.com/techn0mad/selcald@v0.3.0"
```

Tested on Linux and macOS (see CI); Windows is untested.

## Usage

```text
selcald analyze  FILE.wav [--alphabet {16,32}] [--save IMAGE | --no-plot]   correlate against each tone over the whole file
selcald receiver FILE.wav [--alphabet {16,32}] [--save IMAGE | --no-plot]   correlate frame by frame (100 ms frames)
selcald spectrum FILE.wav [--alphabet {16,32}] [--save IMAGE | --no-plot]   power spectrum with the tones marked
selcald binsize  [--rate HZ]... [--alphabet {16,32}]                       DFT block sizes that best fit the tones
selcald record   [OUT.wav] [--seconds N]               record 16 kHz mono audio (default 2.5 s to out.wav)
```

Input must be a mono WAV file of at least 0.1 s, sampled at 8000, 11025, 12000,
16000, 22050, 44100 or 48000 Hz. The plotting commands open a window by default;
`--save plot.png` (or `.svg`, `.pdf`, ...) writes the figure instead, and
`--no-plot` prints results only. For `binsize`, repeat `--rate` for several
rates (default: 44100 32000 22050 16000 11025 8000 4000). Run
`selcald COMMAND --help` for details.

### Choosing the alphabet

By default the tools look for the original 16 tones (A–S). `--alphabet 32`
adds the 16 tones of SELCAL 32 (T–Z and 1–9), which interleave with the
original ones (T–8 each halfway between two of them, 9 above S), so
neighbouring tones are only about 5.3 % apart instead of 10.9 % (as little as
16.6 Hz, between A and T).

That makes SELCAL 32 much less tolerant of frequency error. In tests with a
synthetic call whose tones were all shifted by the same amount, as SSB
mistuning does, `analyze` decoded it reliably with 32 tones only within about
±4 Hz (beyond that the result is erratic: at 11 kHz it failed at ±5 and ±6 Hz
but succeeded again at +7 Hz). With 16 tones it decoded the call at least
±10 Hz off at every sample rate tested, and ±30 Hz off at 11 and 44 kHz. Use
`--alphabet 32` for audio that is accurately tuned (for example demodulated as
AM, or SSB tuned to within a few hertz), or when a call may use the SELCAL 32
tones; otherwise keep the default. On the recordings in `test/live/` (which predate SELCAL 32 and
include some with 20–30 Hz of tuning error), the 32-tone alphabet identified
the four tones correctly in 65 of 85 named recordings, against 67 with 16
tones.

Sample recordings are in [`test/live/`](test/live/README.md). They aren't
installed with the package; clone the repository, or download one:

```sh
curl -LO https://github.com/techn0mad/selcald/raw/v0.3.0/test/live/abcd1.wav
```

`analyze` prints a log10 correlation score per tone. `abcd1.wav` carries the
code AB-CD, so A, B, C and D score highest:

```console
$ selcald analyze test/live/abcd1.wav --no-plot
file:  test/live/abcd1.wav  rate:  11025  len:  29237
length after decimation:  29237
A: 15.28991064212356
B: 14.94279389930749
C: 15.286640861220862
D: 14.919100698516802
E: 13.683713200588855
...
S: 12.77106722973278
```

Its plot shows one correlation trace per tone, A at the top to S at the
bottom, over the length of the file; each tone pair appears as raised traces
for about a second, one pair after the other.

`receiver` does the same per 100 ms frame, bracketing the two strongest tones
in each frame (tones below the frame's average are shown as `.`). Here the
A-B pair occupies frames 2–12 and the C-D pair starts at frame 14:

```console
$ selcald receiver test/live/abcd1.wav --no-plot
file:  test/live/abcd1.wav  rate:  11025  len:  29237
length after decimation:  29237
 Index     A      B      C      D      E      F      G      H      J      K  ...
     0:  9.44 [9.74] 9.41  9.63  9.51  9.51    .   [9.68]   .    9.48    .   ...
...
     2: [13.81][13.43] 12.60  12.38  12.12  12.10    .      .      .      .   ...
...
    12: [13.24][12.94] 12.45  12.25  12.06  11.85    .      .      .      .   ...
    13:  10.34 [10.69] 10.44 [10.65] 10.29  10.57  10.56  10.43    .      .   ...
    14:  12.51  12.66 [13.81][13.40] 12.44  12.24    .      .      .      .   ...
...
```

Its plot is the 3-D surface shown at the top of this page.

Errors (missing, non-WAV or too-short files, stereo input, NaN or infinite
samples, unsupported sample rates) are reported on stderr with exit status 1; command-line usage errors
exit with status 2. Digitally silent input is not an error: every tone scores
`-inf`.

The same functionality is available from Python, e.g.
`selcald.analyze.analyze(path)` returns a matplotlib `Figure`, and
`selcald.tones` has the tone table and alphabets (`Tone.lookup("Juliett")`,
`Tone.nearest(714.7)`, `SELCAL16`, `SELCAL32`; pass `alphabet=SELCAL32` to the
tools), and `selcald.codes.SelcalCode.parse("AB-CD")` validates a code.

## Development

Development needs [uv](https://docs.astral.sh/uv/) 0.13.x, the version CI uses.

```sh
git clone https://github.com/techn0mad/selcald && cd selcald
uv sync                      # create .venv with the package and dev tools
uv run --locked nox          # run every check CI runs, on Python 3.11–3.14
```

Each CI job runs one [nox](https://nox.thea.codes/) session, so any CI result
can be reproduced locally. See [CONTRIBUTING.md](CONTRIBUTING.md) for the
individual sessions, pre-commit hooks and conventions.

Not implemented yet: live decoding (the daemon) and automatic detection of the
four-letter code; see the design notes below.

Changes between versions are listed in [CHANGELOG.md](CHANGELOG.md).

## License

BSD 3-Clause; see [LICENSE](LICENSE). The sample recordings in `test/live/`
come from the sources listed in [test/live/README.md](test/live/README.md).

## Background and design notes

### [Selective Calling (SELCAL)][1]

SELCAL is a technique that allows a ground radio operator to alert an
aircrew that the operator wishes to communicate with that aircraft.

Because of the background noise level experienced on HF radio frequencies,
aircrews usually prefer to turn down the audio level of their HF receiver
until alerted via SELCAL of a message specifically intended for their
aircraft. When the ground station operator wishes to communicate with an
aircraft, the operator enters into the SELCAL encoder the 4-letter code of that aircraft,
which is usually included in its flight plan, and transmits that code over the
assigned radio channel. All aircraft monitoring that channel receive the
SELCAL broadcast, but only those (preferably only one) that have been
programmed with that 4-letter code will respond by sounding a chime or
otherwise alerting the crew. The crew will then set their volume control
higher to listen to the voice traffic and, using ICAO recommended radio
procedures, assure that the message is intended for them.

### SELCAL specification

The original specification for the selcal system is found in
"ARINC Characteristic 714-6-1990", published on August 15, 1990 (reference 2).
SELCAL 32 is specified in ARINC Characteristic 714A (2015; reference 10) and in
ICAO Annex 10, Volume III, Part II, §3 as amended by Amendment 91 (adopted
6 November 2020, applicable from 3 November 2022; reference 7), which made the
characteristics below mandatory ("shall") and added the 16 new tones. The key
attributes of selcal codes are as follows:

#### General

Selective calling is accomplished by the coder of the ground transmitter
sending coded tone pulses to the aircraft receiver and decoder. Each
transmitted code is made up of two consecutive tone pulses, with each pulse
containing two simultaneously-transmitted tones.

#### Transmitted Code

When the ground operator desires to call a particular aircraft, they press
the buttons corresponding to the code assigned to that aircraft. The coder
then keys the transmitter on the air causing to be transmitted two
consecutive tone pulses of 1.0 +/- 0.25 sec. duration, separated by an
interval of 0.2 +/- 0.1 sec. which makes up the code. Each tone pulse
consists of two simultaneously-transmitted tones. The call should consist
of one transmitted code without repetition.

#### Stability

The frequency of transmitted codes should be held to +/- 0.15% tolerance to
insure proper operation of the airborne decoder.

**NOTE:** The specification does not indicate the required frequency accuracy of
the receiver. Given that research (references 3 and 4) shows that doppler spreads of
5-20 Hz over polar paths are possible, it seems that as a practical matter,
the receiver frequency tolerances have to be more relaxed than the transmitter
frequency tolerances. In addition, practical experience has shown that various
ground stations do not appear to follow the +/- 0.15% tolerance regardless. An
initial estimate of a receiver tolerance of 2-2.5% for the tones should be
sufficient to mitigate transmitter, receiver, and sound card frequency errors.
This issue more or less disappears if the source of audio is an AM receiver,
rather than a SSB one, since the SELCALs are sent as SC-USB, they can be
demodulated with an AM receiver with no frequency error, other than the transmitter
and ionospheric contributions. Based on a cursory analysis of the live
data available, it seems that it is quite easy to have a combination of
receiver frequency and soundcard clock errors that sum to 50 Hz or more.
This easily puts the tones out of any reasonable detection band.

#### Distortion

Overall audio distortion present on the transmitted RF signal should not
exceed 15%.

#### Percent Modulation

The RF signals transmitted by the ground radio station should contain within
3 dB of equal amounts of the two modulating tones. The combination of tones
should result in a modulation envelope having a nominal modulation percentage
of 90% and in no case less than 60%.

#### Transmitted Tones

Tone codes are made up of various combinations of the following tones and
are designated by letter as indicated. The original 16 tones:

Note: The tones are spaced by 10^(0.045)-1 (approximately 10.9%)

| Designation | Nominal Frequency (Hz) | Minimum  | Maximum  | Width |
| ----------- | ---------------------- | -------- | -------- | ----- |
| A           | 312.60                 | 312.13   | 313.07   | 0.94  |
| B           | 346.70                 | 346.18   | 347.22   | 1.04  |
| C           | 384.60                 | 384.02   | 385.18   | 1.15  |
| D           | 426.60                 | 425.96   | 427.24   | 1.28  |
| E           | 473.20                 | 472.49   | 473.91   | 1.42  |
| F           | 524.80                 | 524.01   | 525.59   | 1.57  |
| G           | 582.10                 | 581.23   | 582.97   | 1.75  |
| H           | 645.70                 | 644.73   | 646.67   | 1.94  |
| J           | 716.10                 | 715.03   | 717.17   | 2.15  |
| K           | 794.30                 | 793.11   | 795.49   | 2.38  |
| L           | 881.00                 | 879.68   | 882.32   | 2.64  |
| M           | 977.20                 | 975.73   | 978.67   | 2.93  |
| P           | 1,083.90               | 1,082.27 | 1,085.53 | 3.25  |
| Q           | 1,202.30               | 1,200.50 | 1,204.10 | 3.61  |
| R           | 1,333.50               | 1,331.50 | 1,335.50 | 4.00  |
| S           | 1,479.10               | 1,476.88 | 1,481.32 | 4.44  |

SELCAL 32 adds 16 tones, designated by letter or number (Annex 10 Table 3-1):
T to 8 each lie halfway on a log scale between two original tones and 9 lies
half a step above S, so all 32 are spaced by 10^(0.0225)-1 (approximately
5.3%):

| Designation | Nominal Frequency (Hz) | Minimum  | Maximum  | Width |
| ----------- | ---------------------- | -------- | -------- | ----- |
| T           | 329.20                 | 328.71   | 329.69   | 0.99  |
| U           | 365.20                 | 364.65   | 365.75   | 1.10  |
| V           | 405.00                 | 404.39   | 405.61   | 1.21  |
| W           | 449.30                 | 448.63   | 449.97   | 1.35  |
| X           | 498.30                 | 497.55   | 499.05   | 1.49  |
| Y           | 552.70                 | 551.87   | 553.53   | 1.66  |
| Z           | 613.10                 | 612.18   | 614.02   | 1.84  |
| 1           | 680.00                 | 678.98   | 681.02   | 2.04  |
| 2           | 754.20                 | 753.07   | 755.33   | 2.26  |
| 3           | 836.60                 | 835.35   | 837.85   | 2.51  |
| 4           | 927.90                 | 926.51   | 929.29   | 2.78  |
| 5           | 1,029.20               | 1,027.66 | 1,030.74 | 3.09  |
| 6           | 1,141.60               | 1,139.89 | 1,143.31 | 3.42  |
| 7           | 1,266.20               | 1,264.30 | 1,268.10 | 3.80  |
| 8           | 1,404.40               | 1,402.29 | 1,406.51 | 4.21  |
| 9           | 1,557.80               | 1,555.46 | 1,560.14 | 4.67  |

#### Received Tones

Receiver windows of ±2 % around each nominal frequency (the default
tolerance of `selcald.tones.Tone.nearest()`). Guard is the gap between this
window's high edge and the next tone's low edge.

| Designation | Nominal Frequency | Low        | High     | Width | Guard |
| ----------- | ----------------- | ---        | ----     | ----- | ----- |
| A           | 312.60            | 306.35     | 318.85   | 12.50 | 20.91 |
| B           | 346.70            | 339.77     | 353.63   | 13.87 | 23.27 |
| C           | 384.60            | 376.91     | 392.29   | 15.38 | 25.78 |
| D           | 426.60            | 418.07     | 435.13   | 17.06 | 28.60 |
| E           | 473.20            | 463.74     | 482.66   | 18.93 | 31.64 |
| F           | 524.80            | 514.30     | 535.30   | 20.99 | 35.16 |
| G           | 582.10            | 570.46     | 593.74   | 23.28 | 39.04 |
| H           | 645.70            | 632.79     | 658.61   | 25.83 | 43.16 |
| J           | 716.10            | 701.78     | 730.42   | 28.64 | 47.99 |
| K           | 794.30            | 778.41     | 810.19   | 31.77 | 53.19 |
| L           | 881.00            | 863.38     | 898.62   | 35.24 | 59.04 |
| M           | 977.20            | 957.66     | 996.74   | 39.09 | 65.48 |
| P           | 1,083.90          | 1,062.22   | 1,105.58 | 43.36 | 72.68 |
| Q           | 1,202.30          | 1,178.25   | 1,226.35 | 48.09 | 80.48 |
| R           | 1,333.50          | 1,306.83   | 1,360.17 | 53.34 | 89.35 |
| S           | 1,479.10          | 1,449.52   | 1,508.68 | 59.16 | --    |

With all 32 tones the ±2 % windows still don't overlap, but the guard between
neighbouring windows shrinks to 3.8–18.0 Hz (see the table below), and a
matched filter's response is wider than that, so frequency error matters
much more (see [Choosing the alphabet](#choosing-the-alphabet)).

#### Table of Tone Frequencies and Derivation of the Frequencies

fN = 10^((N-1) x 0.045 + 2). For the first tone, N=12, second N=13, etc.

| Designation | Log Frequency | Frequency (Hz) |
| ----------- | ------------- | -------------- |
| A           | 2.495         | 312.6          |
| B           | 2.540         | 346.7          |
| C           | 2.585         | 384.6          |
| D           | 2.630         | 426.6          |
| E           | 2.675         | 473.2          |
| F           | 2.720         | 524.8          |
| G           | 2.765         | 582.1          |
| H           | 2.810         | 645.7          |
| J           | 2.855         | 716.1          |
| K           | 2.900         | 794.3          |
| L           | 2.945         | 881.0          |
| M           | 2.990         | 977.2          |
| P           | 3.035         | 1083.9         |
| Q           | 3.080         | 1202.3         |
| R           | 3.125         | 1333.5         |
| S           | 3.170         | 1479.1         |

For SELCAL 32, the same formula with half the step, fN = 10^((N-1) x 0.0225 + 2),
gives all 32 tones, starting with N=23 for A. In frequency order, with the
±2 % receiver windows:

| N  | Designation | Log Frequency | Frequency (Hz) | Low (−2 %) | High (+2 %) | Guard |
| -- | ----------- | ------------- | -------------- | ---------- | ----------- | ----- |
| 23 | A           | 2.4950        | 312.6          | 306.35     | 318.85      | 3.76  |
| 24 | T           | 2.5175        | 329.2          | 322.62     | 335.78      | 3.98  |
| 25 | B           | 2.5400        | 346.7          | 339.77     | 353.63      | 4.26  |
| 26 | U           | 2.5625        | 365.2          | 357.90     | 372.50      | 4.40  |
| 27 | C           | 2.5850        | 384.6          | 376.91     | 392.29      | 4.61  |
| 28 | V           | 2.6075        | 405.0          | 396.90     | 413.10      | 4.97  |
| 29 | D           | 2.6300        | 426.6          | 418.07     | 435.13      | 5.18  |
| 30 | W           | 2.6525        | 449.3          | 440.31     | 458.29      | 5.45  |
| 31 | E           | 2.6750        | 473.2          | 463.74     | 482.66      | 5.67  |
| 32 | X           | 2.6975        | 498.3          | 488.33     | 508.27      | 6.04  |
| 33 | F           | 2.7200        | 524.8          | 514.30     | 535.30      | 6.35  |
| 34 | Y           | 2.7425        | 552.7          | 541.65     | 563.75      | 6.70  |
| 35 | G           | 2.7650        | 582.1          | 570.46     | 593.74      | 7.10  |
| 36 | Z           | 2.7875        | 613.1          | 600.84     | 625.36      | 7.42  |
| 37 | H           | 2.8100        | 645.7          | 632.79     | 658.61      | 7.79  |
| 38 | 1           | 2.8325        | 680.0          | 666.40     | 693.60      | 8.18  |
| 39 | J           | 2.8550        | 716.1          | 701.78     | 730.42      | 8.69  |
| 40 | 2           | 2.8775        | 754.2          | 739.12     | 769.28      | 9.13  |
| 41 | K           | 2.9000        | 794.3          | 778.41     | 810.19      | 9.68  |
| 42 | 3           | 2.9225        | 836.6          | 819.87     | 853.33      | 10.05 |
| 43 | L           | 2.9450        | 881.0          | 863.38     | 898.62      | 10.72 |
| 44 | 4           | 2.9675        | 927.9          | 909.34     | 946.46      | 11.20 |
| 45 | M           | 2.9900        | 977.2          | 957.66     | 996.74      | 11.87 |
| 46 | 5           | 3.0125        | 1029.2         | 1,008.62   | 1,049.78    | 12.44 |
| 47 | P           | 3.0350        | 1083.9         | 1,062.22   | 1,105.58    | 13.19 |
| 48 | 6           | 3.0575        | 1141.6         | 1,118.77   | 1,164.43    | 13.82 |
| 49 | Q           | 3.0800        | 1202.3         | 1,178.25   | 1,226.35    | 14.53 |
| 50 | 7           | 3.1025        | 1266.2         | 1,240.88   | 1,291.52    | 15.31 |
| 51 | R           | 3.1250        | 1333.5         | 1,306.83   | 1,360.17    | 16.14 |
| 52 | 8           | 3.1475        | 1404.4         | 1,376.31   | 1,432.49    | 17.03 |
| 53 | S           | 3.1700        | 1479.1         | 1,449.52   | 1,508.68    | 17.96 |
| 54 | 9           | 3.1925        | 1557.8         | 1,526.64   | 1,588.96    | --    |

#### Code Rules

A code is two pairs of designators, sent as two pulses (e.g. AC-BD). As given
by ICAO SAM/IG/23-WP/12 (reference 8): no designator may repeat, and within
each pair the lowest designator is written first ("'A' must be before 'F' or
'D' must be before '3' or '5' must be before '8'"); the two pairs are not
ordered relative to each other. That gives C(16,2) × C(14,2) = 10,920 codes
from the original 16 tones and C(32,2) × C(30,2) = 215,760 from all 32.

**Assumption:** for a pair that mixes an original and a SELCAL 32 tone,
`selcald.codes` takes "lowest" to mean designator order (A–S, then T–Z, then
1–9, the order of Annex 10 Table 3-1), so `BT` is valid and `TB` is not,
although T (329.2 Hz) is lower in frequency than B (346.7 Hz). The examples
above fit this but don't decide it, and neither Annex 10 nor ASRI's SELCAL
User's Guide (reference 9) states the rule; ARINC 714A may.

### Challenges for SSB Receivers

It is important to note that "real" selcal receivers use AM demodulators to
receive the suppressed carrier (SC) transmissions from the ground stations, and
so for them, the audio tones received will be effectively the same as those
transmitted by the ground stations. The tones are then decoded and used to
either signal the user of the call, or to automatically unmute a separate SSB
receiver.

For hobbyist uses, there is typically only one receiver, and it is a SSB
receiver. This adds additional errors to the received tones, based on offsets
in the tuned frequency and the carrier injection (BFO) frequency. One possible
solution to this problem is to step back from trying to determine the
frequencies of the individual tones and to instead verify that:

1. There are two tones present
2. The difference in frequency between the two tones matches a pair of known
   tones in the alphabet

#### Table of Tone Frequency Differences (original 16 tones)

| Tone      | Frequency | A      | B      | C      | D      | E      | F      | G      | H      | J      | K      | L      | M      | P      | Q      | R      | S      |
| --------- | --------- | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ | ------ |
|           |           | 312.6  | 346.7  | 384.6  | 426.6  | 473.2  | 524.8  | 582.1  | 645.7  | 716.1  | 794.3  | 881.0  | 977.2  | 1083.9 | 1202.3 | 1333.5 | 1479.1 |
| A         | 312.6     | 0.0    |        |        |        |        |        |        |        |        |        |        |        |        |        |        |        |
| B         | 346.7     | 34.1   | 0.0    |        |        |        |        |        |        |        |        |        |        |        |        |        |        |
| C         | 384.6     | 72.0   | 37.9   | 0.0    |        |        |        |        |        |        |        |        |        |        |        |        |        |
| D         | 426.6     | 114.0  | 79.9   | 42.0   | 0.0    |        |        |        |        |        |        |        |        |        |        |        |        |
| E         | 473.2     | 160.6  | 126.5  | 88.6   | 46.6   | 0.0    |        |        |        |        |        |        |        |        |        |        |        |
| F         | 524.8     | 212.2  | 178.1  | 140.2  | 98.2   | 51.6   | 0.0    |        |        |        |        |        |        |        |        |        |        |
| G         | 582.1     | 269.5  | 235.4  | 197.5  | 155.5  | 108.9  | 57.3   | 0.0    |        |        |        |        |        |        |        |        |        |
| H         | 645.7     | 333.1  | 299.0  | 261.1  | 219.1  | 172.5  | 120.9  | 63.6   | 0.0    |        |        |        |        |        |        |        |        |
| J         | 716.1     | 403.5  | 369.4  | 331.5  | 289.5  | 242.9  | 191.3  | 134.0  | 70.4   | 0.0    |        |        |        |        |        |        |        |
| K         | 794.3     | 481.7  | 447.6  | 409.7  | 367.7  | 321.1  | 269.5  | 212.2  | 148.6  | 78.2   | 0.0    |        |        |        |        |        |        |
| L         | 881.0     | 568.4  | 534.3  | 496.4  | 454.4  | 407.8  | 356.2  | 298.9  | 235.3  | 164.9  | 86.7   | 0.0    |        |        |        |        |        |
| M         | 977.2     | 664.6  | 630.5  | 592.6  | 550.6  | 504.0  | 452.4  | 395.1  | 331.5  | 261.1  | 182.9  | 96.2   | 0.0    |        |        |        |        |
| P         | 1083.9    | 771.3  | 737.2  | 699.3  | 657.3  | 610.7  | 559.1  | 501.8  | 438.2  | 367.8  | 289.6  | 202.9  | 106.7  | 0.0    |        |        |        |
| Q         | 1202.3    | 889.7  | 855.6  | 817.7  | 775.7  | 729.1  | 677.5  | 620.2  | 556.6  | 486.2  | 408.0  | 321.3  | 225.1  | 118.4  | 0.0    |        |        |
| R         | 1333.5    | 1020.9 | 986.8  | 948.9  | 906.9  | 860.3  | 808.7  | 751.4  | 687.8  | 617.4  | 539.2  | 452.5  | 356.3  | 249.6  | 131.2  | 0.0    |        |
| S         | 1479.1    | 1166.5 | 1132.4 | 1094.5 | 1052.5 | 1005.9 | 954.3  | 897.0  | 833.4  | 763.0  | 684.8  | 598.1  | 501.9  | 395.2  | 276.8  | 145.6  | 0.0    |

### Signal Processing

Detection of the selcal tones is quite similar to DTMF tone detection, and
this has been well documented. There are several approaches available:

1. Bandpass filter bank and energy detectors (i.e. analog implementation approach)
2. Discrete FFT and energy detection in bins containing selcal tones
3. Goertzel algorithm for fast DFT (see <https://en.wikipedia.org/wiki/Goertzel_algorithm>)
4. Chirp-Z transform for DFT (see <https://en.wikipedia.org/wiki/Bluestein%27s_FFT_algorithm>)
5. MUSIC algorithm (see <https://en.wikipedia.org/wiki/Multiple_signal_classification>)
6. ESPRIT algorithm (see <https://en.wikipedia.org/wiki/Estimation_of_signal_parameters_via_rotational_invariance_techniques>)
7. Wavelet transform and convolution (seems highly advanced)
8. Q Transform (handles geometric spacing of tones/bins much better)

The implementation should take into account characteristics of the HF radio medium:

* Often poor signal/noise ratio
* Frequent ionospheric and auroral fading and flutter
* Slight doppler due to relative ionospheric motion

These imply that unlike DTMF decoder implementations, a series of measurements should
be made during the signal and a final decision determined from statistical analysis
of the raw measurements. Based on the highest baseband frequency of approximately
1500 Hz, this means that any audio sampling rate above 4000 samples/second should work
fine (the current tools accept 8000, 11025, 12000, 16000, 22050, 44100 and 48000 Hz). Looking at the post-detection stage, we can see that the gap between the two tone
groups is specified as 200 mS +/- 100 mS, so in the worst case, the gap could be 100 mS.
Following Nyquist and sampling theory, this means that in that 100 mS period, we need to
check for the presence or absence of signal at least twice, or once every 50 mS. The actual
numbers will vary based on audio sampling rates, but for the typical 44100 samples/second
rate of modern sound cards, this leads us to use a block size of 2048 (using a nice round
binary number) and a post-processing sample rate of 2048/44100 or 46.4 mS. This also means
that we need to window this sample size appropriately and choose an algorithm for tone
detection that is "comfortable" with this block size.

After considerable trawling through the Internet, and discarding many approaches
(see above) that are oriented toward detecting _unknown_ tones, it seems that
theoretically, the ideal approach is to use [cross-correlation][5] of the input signal with
_known_ signals to detect their presence, otherwise known as [matched filtering][6].

The figure below shows the cross-correlation between the received SELCAL "JRAE" and each
of the 16 tones in the alphabet. The lines are ordered from tone A on the top to tone
S on the bottom, and 2.5 to 3.0 seconds of time run from left to right.

![16 Channel matched filter](doc/16channel.png "Receiving SELCAL JRAE on 16 channel matched filter receiver")

Some care must be taken in selecting the block size, as it is a tradeoff between
integrating more signal power to improve cross-correlation detection, and added
difficulty in detecting the silent period between the tone groups. As mentioned
earlier, presumably for direct detection of the shortest possible silent period,
blocks should be less than 50 mS, but this would result in requiring detection
based on only 15 cycles (312.6 Hz * 0.05 sec) for the lowest frequency tone.

![Cross-correlation demonstration](doc/cross-correlation.png "Demonstration of cross-correlation")

The normal source of sampled audio is the soundcard interface.
After some digging, it seems that PortAudio would be a good choice for an audio interface
API, since it provides both a degree of platform independence and isolates the application
from the various underlying audio frameworks (e.g. ALSA, PulseAudio, Core Audio, sndio).
In general, lower sampling rates are preferred due to the reduced processing load,
as are fixed point DSP implementations versus floating point implementations.

#### How the current tools work

`analyze` and `receiver` decimate the input to about 11 kHz (9.6 kHz for 48 kHz
input; 8, 12 and 16 kHz input is used as is), apply an 8th-order (16-pole)
Butterworth band-pass of 270–1700 Hz, and cross-correlate the result with a sine
template for each tone of the chosen alphabet: 2000 samples (125–250 ms, depending on the
rate) over the whole file for `analyze`, one 100 ms frame at a time for
`receiver`. A tone with no correlation at all (digital silence) scores `-inf`.
`spectrum` decimates to 4.4–11 kHz (keeping the whole band inside the anti-alias
filter), applies the same band-pass and plots a Welch power spectrum. The shared
pieces live in `selcald.dsp` and `selcald.tones`.

#### Pseudocode for a live decoder (not yet implemented)

    Clear the result buffer
    Clear the tones
    Set state to idle
    Set the threshold to 50%
    While true
        Capture one block of audio (~100 mS)
        Decimate it by 10
        For each tone in the alphabet
            Cross correlate the audio with the tone
            If the correlation is greater than the threshold
                Save the result in the buffer
            Else
                Add the correlation to the threshold and average
        If there are > 800 mS of results in the buffer
            If the last result was silence (no tones)
                For each tone in the alphabet
                    If there is a majority of results in the buffer
                        Then the current tone is detected
                If two tones are detected
                    If the state is idle
                        Set the state to two tones
                        Save the two tones
                    If the state is two tones
                        Return the four tones
                    Clear the result buffer
                    Clear the tones
                    Set the state to idle

## References

[1]: https://asri.aero/selcal/ "Aviation Spectrum Resources Inc.: SELCAL"
[5]: https://en.wikipedia.org/wiki/Cross-correlation "Cross-correlation"
[6]: https://en.wikipedia.org/wiki/Matched_filter "Matched filter"

1. Aviation Spectrum Resources, Inc., *SELCAL*: <https://asri.aero/selcal/>
   (originally retrieved 3 November 2013); see also the ASRI
   [SELCAL User's Guide](doc/100812-ASRI-SELCAL-Users-Guide-61742-Rev-B.pdf)
   in `doc/`.
2. ARINC Characteristic 714-6, *Mark 3 Airborne SELCAL System*, chapter 2;
   15 August 1990. (Published by ARINC Industry Activities; not freely available.)
3. E. M. Warrington et al., *Propagation of HF radio waves over northerly paths:
   measurements, simulation and systems aspects*, University of Leicester.
4. A. J. Stocker, E. M. Warrington and D. R. Siddle (2013), *Observations of
   Doppler and delay spreads on HF signals received over polar cap and trough
   paths at various stages of the solar cycle*, Radio Science 48, 638–645,
   [doi:10.1002/2013RS005264](https://doi.org/10.1002/2013RS005264).
5. [Cross-correlation](https://en.wikipedia.org/wiki/Cross-correlation) (Wikipedia).
6. [Matched filter](https://en.wikipedia.org/wiki/Matched_filter) (Wikipedia).
7. ICAO Annex 10, *Aeronautical Telecommunications*, Volume III, Part II, §3
   (SELCAL), as amended by Amendment 91 (adopted 6 November 2020, effective
   22 March 2021, applicable 3 November 2022). The amendment text, including
   Table 3-1, is reproduced in ICAO APAC CNS SG/28 WP/21 (2024):
   <https://www.icao.int/sites/default/files/APAC/Meetings/2024/2024%20CNS%20SG-28/3-Working%20Papers/WP21_ICAO-AI-5-Amendment-91-to-Annex-10-Volume-III-on-Selective-Calling-Codes.pdf>
8. ICAO SAM/IG/23-WP/12, *Expansion of the SELCAL code (SELCAL 32)*, 2019,
   with ASRI's DCIWG/2-WP/15 as its appendix:
   <https://www.icao.int/sites/default/files/sp-files/SAM/Documents/2019-06901-SAMIG23/SAMIG23_WP12%20SELCAL.pdf>
   (Spanish version, NE/12:
   <https://www.icao.int/sites/default/files/sp-files/SAM/Documents/2019-06901-SAMIG23/SAMIG23_NE12%20SELCAL.pdf>).
9. Aviation Spectrum Resources, Inc., *SELCAL Users Guide*, Rev E, 10 September 2024:
   <https://asri.aero/wp-content/uploads/2021/11/20240910-ASRI-SELCAL-Users-Guide.pdf>;
   see also <https://asri.aero/selcal/selcal-32/>.
10. ARINC Characteristic 714A, *Mark 4 Airborne Selective Calling (SELCAL)*, 2015
    (published by SAE ITC; not freely available):
    <https://aviation-ia.sae-itc.com/standards/arinc714a-714a-mark-4-airborne-selective-calling-selcal>
