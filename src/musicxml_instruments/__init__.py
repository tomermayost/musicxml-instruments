"""Clean-room MIT Python library for MusicXML 4.0 instrument metadata and emission."""

from __future__ import annotations

from .logging_utils import PACKAGE_LOGGER_NAME, VALID_LOG_LEVELS, configure_logging, get_logger
from .models import (
    Clef,
    InstrumentFamily,
    InstrumentSpec,
    ResolvedInstrument,
    Transposition,
)

__version__ = "0.1.0"

__all__ = [
    "PACKAGE_LOGGER_NAME",
    "VALID_LOG_LEVELS",
    "Clef",
    "InstrumentFamily",
    "InstrumentSpec",
    "ResolvedInstrument",
    "Transposition",
    "__version__",
    "configure_logging",
    "get_logger",
]
