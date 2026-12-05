# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""SELCAL codes: four tones sent as two pulses of two tones each, e.g. AB-CD.

Code-formation rules, as stated by ICAO SAM/IG/23-WP/12 (2019, Appendix:
ASRI's DCIWG/2-WP/15) and consistent with the published code counts:

* A code has four designators in two pairs; the pairs are sent one after the
  other, the two tones of a pair simultaneously.
* No designator may repeat within a code.
* Within each pair, "the first character ... must be shown with the lowest
  alphanumeric character first", e.g. 'A' before 'F', 'D' before '3', '5'
  before '8'.
* The two pairs are not ordered relative to each other (the standard example
  is AC-BD).

ASSUMPTION: for a pair that mixes an original tone and a SELCAL 32 tone,
"lowest" is taken to mean designator order (A..S, then T..Z, then 1..9: the
order of ICAO Annex 10 Table 3-1), not frequency order. So "BT" is valid and
"TB" is not, although T (329.2 Hz) is lower in frequency than B (346.7 Hz).
WP/12's examples fit this but don't decide it, and neither Annex 10
(Amendment 91) nor ASRI's SELCAL User's Guide (Rev E, 2024) states the rule.
ARINC 714A, which we haven't been able to consult, may.
"""

import math
import re
from dataclasses import dataclass

from selcald.tones import SELCAL16, SELCAL32, Tone

# Two pairs of ASCII letters/digits, optionally separated by one hyphen and/or
# spaces: "AB-CD", "ABCD", "AB CD", " ab - cd ".
_CODE = re.compile(r"\s*([A-Za-z0-9]{2})\s*-?\s*([A-Za-z0-9]{2})\s*", re.ASCII)

# Position of each tone in designator order (Annex 10 Table 3-1).
_ORDER = {tone: i for i, tone in enumerate(SELCAL32)}

Pair = tuple[Tone, Tone]


@dataclass(frozen=True)
class SelcalCode:
    """A valid SELCAL code. Build one with :meth:`parse`."""

    pulses: tuple[Pair, Pair]

    @classmethod
    def parse(cls, text: str, alphabet: tuple[Tone, ...] | None = None) -> "SelcalCode":
        """Parse a code such as ``"AB-CD"`` (also ``"abcd"``, ``"AB CD"``).

        Args:
            text: The code.
            alphabet: Tones allowed (default: all 32, so any valid code).

        Raises:
            ValueError: if ``text`` isn't a valid code in ``alphabet``.
        """
        tones = SELCAL32 if alphabet is None else alphabet
        match = _CODE.fullmatch(text)
        if match is None:
            raise ValueError(
                f"a SELCAL code is two pairs of designators, e.g. AB-CD or ABCD: {text!r}"
            )
        try:
            found = [Tone.lookup(d) for d in match.group(1) + match.group(2)]
        except ValueError as exc:
            raise ValueError(f"{text!r}: {exc}") from None
        outside = [t for t in found if t not in tones]
        if outside:
            raise ValueError(
                f"{text!r} uses {', '.join(map(str, outside))}, not in the"
                f" {len(tones)}-tone alphabet"
            )
        if len(set(found)) != 4:
            raise ValueError(f"a designator may not repeat within a code: {text!r}")
        pulses = ((found[0], found[1]), (found[2], found[3]))
        for first, second in pulses:
            if _ORDER[first] > _ORDER[second]:
                raise ValueError(
                    f"{text!r}: within a pair the lowest designator comes first"
                    f" (order A..S, T..Z, 1..9), so {second}{first}, not {first}{second}"
                )
        return cls(pulses)

    @property
    def tones(self) -> tuple[Tone, Tone, Tone, Tone]:
        """The four tones in transmission order."""
        (a, b), (c, d) = self.pulses
        return (a, b, c, d)

    @property
    def requires_selcal32(self) -> bool:
        """True if the code uses any tone added by SELCAL 32."""
        return any(t not in SELCAL16 for t in self.tones)

    def __str__(self) -> str:
        (a, b), (c, d) = self.pulses
        return f"{a}{b}-{c}{d}"


def code_count(alphabet: tuple[Tone, ...]) -> int:
    """Number of valid codes from ``alphabet`` (10,920 for 16 tones, 215,760 for 32)."""
    n = len(alphabet)
    return math.comb(n, 2) * math.comb(n - 2, 2)
