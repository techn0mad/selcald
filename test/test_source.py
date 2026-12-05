# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Checks that apply to every module's source text."""

import warnings
from pathlib import Path

import pytest

SRC = Path(__file__).parent.parent / "src" / "selcald"
MODULES = sorted(SRC.glob("*.py"))


@pytest.mark.parametrize("path", MODULES, ids=lambda p: p.name)
def test_compiles_without_warnings(path: Path) -> None:
    # e.g. `x is 0` raises SyntaxWarning: "is" with 'int' literal
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        compile(path.read_text(), str(path), "exec")
