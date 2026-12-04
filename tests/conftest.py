"""Shared pytest fixtures for musicxml-instruments."""

from __future__ import annotations

import logging

import pytest


@pytest.fixture(autouse=True)
def _reset_pkg_logger():
    """Keep package logger clean across tests."""
    logger = logging.getLogger("musicxml_instruments")
    yield
    for h in list(logger.handlers):
        if getattr(h, "_musicxml_instruments_managed", False):
            logger.removeHandler(h)
            h.close()
    logger.setLevel(logging.NOTSET)
    logger.propagate = True
