# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""The 16 SELCAL tones (ARINC 714 / ICAO Annex 10).

Each tone is identified by its designator letter. 16-tone SELCAL uses the
letters A to S, excluding I, N and O.
"""

from enum import Enum


class Tone(Enum):
    """A SELCAL tone; the member name is its designator, the value its frequency in Hz."""

    A = 312.6
    B = 346.7
    C = 384.6
    D = 426.6
    E = 473.2
    F = 524.8
    G = 582.1
    H = 645.7
    J = 716.1
    K = 794.3
    L = 881.0
    M = 977.2
    P = 1083.9
    Q = 1202.3
    R = 1333.5
    S = 1479.1

    @property
    def letter(self) -> str:
        """Designator letter, e.g. ``"J"``."""
        return self.name

    @property
    def frequency(self) -> float:
        """Nominal tone frequency in Hz."""
        return float(self.value)

    @property
    def phonetic(self) -> str:
        """ICAO phonetic-alphabet name, e.g. ``"Juliett"``."""
        return _PHONETIC[self.name]

    def __str__(self) -> str:
        return self.name

    @classmethod
    def lookup(cls, text: str) -> "Tone":
        """Find a tone by letter or phonetic name (case-insensitive).

        Accepts the ICAO spellings (Alfa, Juliett) and the common
        variants Alpha, Juliet and Juliette.

        Raises:
            ValueError: if ``text`` names no SELCAL tone.
        """
        key = text.strip().upper()
        if key in cls.__members__:
            return cls[key]
        letter = _BY_NAME.get(key)
        if letter is None:
            raise ValueError(f"not a SELCAL tone: {text!r}")
        return cls[letter]

    @classmethod
    def nearest(cls, frequency: float, tolerance: float = 0.02) -> "Tone | None":
        """Return the tone closest to ``frequency``, or None.

        Args:
            frequency: Measured frequency in Hz.
            tolerance: Maximum relative error, e.g. 0.02 for +/-2 %. Because
                of float rounding, a frequency exactly on the edge may fall
                just outside.
        """
        best = min(cls, key=lambda t: abs(frequency / t.frequency - 1))
        if abs(frequency / best.frequency - 1) <= tolerance:
            return best
        return None


_PHONETIC = {
    "A": "Alfa",
    "B": "Bravo",
    "C": "Charlie",
    "D": "Delta",
    "E": "Echo",
    "F": "Foxtrot",
    "G": "Golf",
    "H": "Hotel",
    "J": "Juliett",
    "K": "Kilo",
    "L": "Lima",
    "M": "Mike",
    "P": "Papa",
    "Q": "Quebec",
    "R": "Romeo",
    "S": "Sierra",
}

_BY_NAME = {name.upper(): letter for letter, name in _PHONETIC.items()}
_BY_NAME.update({"ALPHA": "A", "JULIET": "J", "JULIETTE": "J"})
