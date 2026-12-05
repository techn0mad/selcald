# SPDX-FileCopyrightText: 2013-2026 Larry Gadallah
# SPDX-License-Identifier: BSD-3-Clause
"""The SELCAL tones and the 16- and 32-tone alphabets.

The tones are defined in ICAO Annex 10, Volume III, Part II, Table 3-1.
The original 16 tones (ARINC 714) are designated A to S, excluding I, N and
O, and are spaced by a factor of 10**0.045. SELCAL 32 (ARINC 714A; Annex 10
Amendment 91, applicable from 3 November 2022) adds 16 tones designated T to
Z and 1 to 9: T..8 each lie halfway (on a log scale) between two original
tones and 9 half a step above S, so the 32 tones are spaced by 10**0.0225.

Designator order is the order of Table 3-1: A..S, then T..Z, then 1..9.
"""

from enum import Enum


class Tone(Enum):
    """A SELCAL tone; the value is its nominal frequency in Hz.

    Member names are the designators, except that the numeric tones are named
    ``N1`` .. ``N9`` (Python names can't start with a digit); use
    :attr:`designator` for the designator itself. Members are defined, and
    iterate, in designator order.
    """

    # Original 16 tones (ARINC 714).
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
    # Tones added by SELCAL 32 (ARINC 714A).
    T = 329.2
    U = 365.2
    V = 405.0
    W = 449.3
    X = 498.3
    Y = 552.7
    Z = 613.1
    N1 = 680.0
    N2 = 754.2
    N3 = 836.6
    N4 = 927.9
    N5 = 1029.2
    N6 = 1141.6
    N7 = 1266.2
    N8 = 1404.4
    N9 = 1557.8

    @property
    def designator(self) -> str:
        """The tone's designator: a letter, or a digit for the numeric tones."""
        return self.name[1:] if self.name.startswith("N") and len(self.name) == 2 else self.name

    @property
    def letter(self) -> str:
        """Alias for :attr:`designator` (kept from before SELCAL 32)."""
        return self.designator

    @property
    def frequency(self) -> float:
        """Nominal tone frequency in Hz."""
        return float(self.value)

    @property
    def phonetic(self) -> str:
        """ICAO phonetic-alphabet name, e.g. ``"Juliett"`` or ``"Nine"``."""
        return _PHONETIC[self.designator]

    def __str__(self) -> str:
        return self.designator

    @classmethod
    def lookup(cls, text: str, alphabet: "tuple[Tone, ...] | None" = None) -> "Tone":
        """Find a tone by designator or phonetic name (case-insensitive).

        Accepts the ICAO spellings (Alfa, Juliett, X-ray, One .. Nine), common
        variants (Alpha, Juliet, Juliette, Xray) and the ICAO radiotelephony
        pronunciations of digits (Tree, Fower, Fife, Niner, ...).

        Args:
            text: Designator or name.
            alphabet: Tones to accept (default: all 32, so any valid designator).

        Raises:
            ValueError: if ``text`` names no tone in ``alphabet``.
        """
        tones = SELCAL32 if alphabet is None else alphabet
        if not text.isascii():  # e.g. "ſ" (long s) would upper-case to "S"
            raise ValueError(f"not a SELCAL tone: {text!r}")
        key = text.strip().upper()
        designator = key if key in _BY_DESIGNATOR else _BY_NAME.get(key)
        if designator is None:
            raise ValueError(f"not a SELCAL tone: {text!r}")
        tone = _BY_DESIGNATOR[designator]
        if tone not in tones:
            raise ValueError(f"not a {len(tones)}-tone SELCAL tone: {text!r}")
        return tone

    @classmethod
    def nearest(
        cls,
        frequency: float,
        tolerance: float = 0.02,
        alphabet: "tuple[Tone, ...] | None" = None,
    ) -> "Tone | None":
        """Return the tone in ``alphabet`` closest to ``frequency``, or None.

        Args:
            frequency: Measured frequency in Hz.
            tolerance: Maximum relative error, e.g. 0.02 for +/-2 %. Because
                of float rounding, a frequency exactly on the edge may fall
                just outside. SELCAL 32 tones are about 5.3 % apart, so a
                tolerance above about 2.6 % can match a neighbouring tone.
            alphabet: Tones to consider (default: :data:`DEFAULT_ALPHABET`,
                the original 16).
        """
        tones = DEFAULT_ALPHABET if alphabet is None else alphabet
        if not tones:
            raise ValueError("alphabet is empty")
        best = min(tones, key=lambda t: abs(frequency / t.frequency - 1))
        if abs(frequency / best.frequency - 1) <= tolerance:
            return best
        return None


#: The original 16 tones (ARINC 714), in designator order.
SELCAL16: tuple[Tone, ...] = tuple(Tone)[:16]
#: All 32 tones (SELCAL 32, ARINC 714A), in designator order.
SELCAL32: tuple[Tone, ...] = tuple(Tone)
#: The alphabet the analysis tools and Tone.nearest() use when none is given:
#: the original 16 tones. Their neighbours are 34 Hz or more apart, so they
#: tolerate far more frequency error (e.g. SSB mistuning) than SELCAL 32's, which
#: can be only 16.6 Hz apart. Pass SELCAL32 to look for the SELCAL 32 tones.
DEFAULT_ALPHABET = SELCAL16

_ALPHABETS = {16: SELCAL16, 32: SELCAL32}


def alphabet(size: int) -> tuple[Tone, ...]:
    """The 16- or 32-tone alphabet."""
    try:
        return _ALPHABETS[size]
    except KeyError:
        raise ValueError(f"SELCAL alphabets have 16 or 32 tones, not {size}") from None


_BY_DESIGNATOR = {tone.designator: tone for tone in Tone}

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
    "T": "Tango",
    "U": "Uniform",
    "V": "Victor",
    "W": "Whiskey",
    "X": "X-ray",
    "Y": "Yankee",
    "Z": "Zulu",
    "1": "One",
    "2": "Two",
    "3": "Three",
    "4": "Four",
    "5": "Five",
    "6": "Six",
    "7": "Seven",
    "8": "Eight",
    "9": "Nine",
}

_BY_NAME = {name.upper(): designator for designator, name in _PHONETIC.items()}
_BY_NAME.update(
    {
        # Common spellings.
        "ALPHA": "A",
        "JULIET": "J",
        "JULIETTE": "J",
        "XRAY": "X",
        # ICAO radiotelephony pronunciations of digits.
        "WUN": "1",
        "TOO": "2",
        "TREE": "3",
        "FOWER": "4",
        "FIFE": "5",
        "AIT": "8",
        "NINER": "9",
    }
)
