"""Configurable verbose logging helpers for ``musicxml_instruments``."""

from __future__ import annotations

import logging
from typing import Optional, TextIO, Union

PACKAGE_LOGGER_NAME = "musicxml_instruments"
VALID_LOG_LEVELS: tuple[str, ...] = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
DEFAULT_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"

_MANAGED_HANDLER_ATTR = "_musicxml_instruments_managed"

_root_pkg_logger = logging.getLogger(PACKAGE_LOGGER_NAME)
if not _root_pkg_logger.handlers:
    _root_pkg_logger.addHandler(logging.NullHandler())


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Return a child logger under ``musicxml_instruments`` (or the root package logger)."""
    if not name or name == PACKAGE_LOGGER_NAME:
        return logging.getLogger(PACKAGE_LOGGER_NAME)
    if name.startswith(f"{PACKAGE_LOGGER_NAME}."):
        return logging.getLogger(name)
    return logging.getLogger(f"{PACKAGE_LOGGER_NAME}.{name}")


def _parse_log_level(level: Union[int, str]) -> int:
    if isinstance(level, bool):
        raise ValueError(f"Invalid log level {level!r}; expected int or one of {VALID_LOG_LEVELS}")
    if isinstance(level, int):
        return level
    text = str(level).strip().upper()
    if text not in VALID_LOG_LEVELS:
        raise ValueError(f"Invalid log level {level!r}; expected one of {VALID_LOG_LEVELS}")
    return int(getattr(logging, text))


def configure_logging(
    level: Union[int, str] = logging.INFO,
    *,
    stream: Optional[TextIO] = None,
    fmt: Optional[str] = None,
    propagate: bool = False,
) -> logging.Logger:
    """Configure the ``musicxml_instruments`` package logger with an explicit level and formatter."""
    numeric_level = _parse_log_level(level)
    logger = logging.getLogger(PACKAGE_LOGGER_NAME)
    logger.setLevel(numeric_level)
    logger.propagate = propagate

    for existing in list(logger.handlers):
        if getattr(existing, _MANAGED_HANDLER_ATTR, False):
            logger.removeHandler(existing)
            existing.close()

    handler = logging.StreamHandler(stream)
    setattr(handler, _MANAGED_HANDLER_ATTR, True)
    handler.setLevel(numeric_level)
    handler.setFormatter(logging.Formatter(fmt or DEFAULT_LOG_FORMAT))
    logger.addHandler(handler)
    logger.debug("Configured %s logging (level=%s)", PACKAGE_LOGGER_NAME, logging.getLevelName(numeric_level))
    return logger
