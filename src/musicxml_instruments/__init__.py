"""Clean-room MIT Python library for MusicXML 4.0 instrument metadata and emission."""

from __future__ import annotations

from .catalog import (
    CATALOG_BY_KEY,
    INSTRUMENT_CATALOG,
    get_instrument,
    iter_instruments,
    known_alias_words,
)
from .logging_utils import PACKAGE_LOGGER_NAME, VALID_LOG_LEVELS, configure_logging, get_logger
from .models import (
    Clef,
    InstrumentFamily,
    InstrumentSpec,
    ResolvedInstrument,
    Transposition,
)
from .musicxml import (
    PITCHED_MIDI_CHANNELS,
    apply_to_score_part,
    build_score_part,
    build_transpose_element,
    pitched_channel_for_index,
    sync_part_transpose,
)
from .normalize import (
    abbreviate_label,
    clean_ocr_label,
    expand_label,
    is_recognized_instrument_label,
    looks_abbreviated_label,
    looks_low_quality_label,
    normalize_accidentals,
)
from .parser import is_unpitched_percussion_label, resolve_instrument

__version__ = "0.1.0"

__all__ = [
    "CATALOG_BY_KEY",
    "INSTRUMENT_CATALOG",
    "PACKAGE_LOGGER_NAME",
    "PITCHED_MIDI_CHANNELS",
    "VALID_LOG_LEVELS",
    "Clef",
    "InstrumentFamily",
    "InstrumentSpec",
    "ResolvedInstrument",
    "Transposition",
    "__version__",
    "abbreviate_label",
    "apply_to_score_part",
    "build_score_part",
    "build_transpose_element",
    "clean_ocr_label",
    "configure_logging",
    "expand_label",
    "get_instrument",
    "get_logger",
    "is_recognized_instrument_label",
    "is_unpitched_percussion_label",
    "iter_instruments",
    "known_alias_words",
    "looks_abbreviated_label",
    "looks_low_quality_label",
    "normalize_accidentals",
    "pitched_channel_for_index",
    "resolve_instrument",
    "sync_part_transpose",
]
