# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""Allow ``python -m selcald``."""

from selcald.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
