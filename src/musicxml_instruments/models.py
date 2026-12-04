"""Frozen data models for MusicXML 4.0 instrument specifications and resolution results."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class InstrumentFamily(str, Enum):
    """Broad orchestration family classification."""

    WOODWIND = "woodwind"
    BRASS = "brass"
    BOWED_STRING = "bowed_string"
    PLUCKED_STRING = "plucked_string"
    KEYBOARD = "keyboard"
    PITCHED_PERCUSSION = "pitched_percussion"
    UNPITCHED_PERCUSSION = "unpitched_percussion"
    VOCAL = "vocal"


@dataclass(frozen=True)
class Clef:
    """Standard MusicXML clef descriptor (e.g. sign='G', line=2)."""

    sign: str
    line: int = 2

    def as_tuple(self) -> tuple[str, str]:
        """Return ``(sign, str(line))`` tuple used by MusicXML XML helpers."""
        return (self.sign, str(self.line))

    @classmethod
    def from_tuple(cls, pair: Optional[tuple[str, str | int]]) -> Optional[Clef]:
        """Construct a ``Clef`` from a ``(sign, line)`` pair, or ``None`` if invalid."""
        if pair is None:
            return None
        sign_raw, line_raw = pair
        sign = str(sign_raw).strip()
        if not sign:
            return None
        try:
            line = int(str(line_raw).strip())
        except ValueError:
            return None
        return cls(sign=sign, line=line)


@dataclass(frozen=True)
class Transposition:
    """Written-to-sounding MusicXML ``<transpose>`` offset and circle-of-fifths key shift."""

    diatonic: int = 0
    chromatic: int = 0
    octave_change: int = 0
    fifths_shift: int = 0

    @property
    def is_transposing(self) -> bool:
        """Return True when written pitch differs from sounding pitch."""
        return self.diatonic != 0 or self.chromatic != 0 or self.octave_change != 0


@dataclass(frozen=True)
class InstrumentSpec:
    """Declarative single-source-of-truth specification for a catalogued instrument."""

    key: str
    canonical_name: str
    plural_name: str
    abbreviation: str
    family: InstrumentFamily
    sound_id: str
    midi_program: int
    transposition: Transposition = Transposition()
    unpitched: bool = False
    keyless_notation: bool = False
    section_capable: bool = False
    section_name: Optional[str] = None
    section_sound_id: Optional[str] = None
    section_midi_program: Optional[int] = None
    default_clef: Optional[Clef] = None
    default_written_key: Optional[str] = None
    key_variants: tuple[tuple[str, str, Transposition], ...] = ()
    aliases: tuple[str, ...] = ()
    abbreviations: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResolvedInstrument:
    """Semantic resolution of an instrument label into MusicXML 4.0 & MIDI metadata."""

    spec: InstrumentSpec
    display_name: str
    abbreviation: str
    sound_id: str
    instrument_name: str
    midi_program: int
    transposition: Transposition
    is_unpitched: bool
    is_section: bool
    is_solo: bool
    keyless_notation: bool
    is_fallback_sound: bool = False
    written_key: Optional[str] = None
    part_designation: Optional[str] = None
    midi_channel: Optional[int] = None

    @property
    def diatonic(self) -> int:
        """Shortcut to ``transposition.diatonic``."""
        return self.transposition.diatonic

    @property
    def chromatic(self) -> int:
        """Shortcut to ``transposition.chromatic``."""
        return self.transposition.chromatic

    @property
    def octave_change(self) -> int:
        """Shortcut to ``transposition.octave_change``."""
        return self.transposition.octave_change

    @property
    def fifths_shift(self) -> int:
        """Shortcut to ``transposition.fifths_shift``."""
        return self.transposition.fifths_shift

    @property
    def is_transposing(self) -> bool:
        """Return True when written pitch differs from sounding pitch."""
        return self.transposition.is_transposing
