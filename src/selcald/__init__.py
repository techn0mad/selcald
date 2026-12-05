# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""SELCAL (selective calling) tone decoder."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("selcald")
except PackageNotFoundError:  # running from a source tree without install
    __version__ = "0+unknown"
