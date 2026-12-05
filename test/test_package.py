# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
import selcald


def test_version_is_set() -> None:
    assert selcald.__version__ and selcald.__version__ != "0+unknown"
