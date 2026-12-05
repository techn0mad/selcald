# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""The ``selcald`` command line: ``selcald <command> [options]``."""

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any


def _add_plot_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("wav", type=Path, help="WAV recording to analyse")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--save", metavar="IMAGE", type=Path,
                       help="write the plot to IMAGE (format from the extension, "
                            "e.g. .png, .svg, .pdf) instead of showing it")
    group.add_argument("--no-plot", action="store_true",
                       help="print results only; don't plot")


def _run_plot_tool(tool: Callable[[str], Any], args: argparse.Namespace) -> int:
    import matplotlib.pyplot as plt

    if args.save or args.no_plot:
        plt.switch_backend("agg")  # no display needed
    fig = tool(str(args.wav))
    if args.save:
        fig.savefig(args.save)
    elif not args.no_plot:
        plt.show()
    plt.close(fig)
    return 0


def _analyze(args: argparse.Namespace) -> int:
    from selcald.analyze import analyze

    return _run_plot_tool(analyze, args)


def _spectrum(args: argparse.Namespace) -> int:
    from selcald.spectrum import spectrum

    return _run_plot_tool(spectrum, args)


def _receiver(args: argparse.Namespace) -> int:
    from selcald.receiver import receiver

    return _run_plot_tool(receiver, args)


def _binsize(args: argparse.Namespace) -> int:
    from selcald import binsize

    binsize.report(args.rate or binsize.DEFAULT_RATES)
    return 0


def _record(args: argparse.Namespace) -> int:
    from selcald import stream

    return stream.run(args)


def build_parser() -> argparse.ArgumentParser:
    from selcald import __version__, stream

    parser = argparse.ArgumentParser(
        prog="selcald", description="SELCAL (selective calling) tone analysis tools.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(title="commands", metavar="COMMAND", required=True)

    p = commands.add_parser(
        "analyze", help="correlate a recording against each tone over the whole file",
        description="Print a log10 correlation score per SELCAL tone and plot "
                    "the correlation trace for each tone.")
    _add_plot_options(p)
    p.set_defaults(func=_analyze)

    p = commands.add_parser(
        "spectrum", help="plot the power spectrum with the SELCAL tones marked",
        description="Plot the Welch power spectrum of a recording, marking each "
                    "SELCAL tone and a +/-2%% band around it.")
    _add_plot_options(p)
    p.set_defaults(func=_spectrum)

    p = commands.add_parser(
        "receiver", help="correlate frame by frame and show the strongest tones",
        description="Print per-frame log10 correlation scores, bracketing the two "
                    "strongest tones in each frame, and plot them as a surface.")
    _add_plot_options(p)
    p.set_defaults(func=_receiver)

    p = commands.add_parser(
        "binsize", help="find DFT block sizes whose bins fit the SELCAL tones",
        description="For each sample rate, search for block sizes whose DFT bin "
                    "centres best match the SELCAL tone frequencies.")
    p.add_argument("--rate", type=int, action="append", metavar="HZ",
                   help="sample rate to search (repeatable; default: "
                        "44100 32000 22050 16000 11025 8000 4000)")
    p.set_defaults(func=_binsize)

    p = commands.add_parser(
        "record", help="record a clip from the default audio input (needs selcald[audio])",
        description="Record mono 16 kHz audio from the default input device to a WAV file.")
    stream.add_arguments(p)
    p.set_defaults(func=_record)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line; return the process exit status."""
    from selcald.dsp import InputError

    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, InputError) as exc:
        # Missing/unreadable files, non-WAV or multi-channel input,
        # unsupported sample rates. Anything else is a bug: let it raise.
        print(f"selcald: error: {exc}", file=sys.stderr)
        return 1
