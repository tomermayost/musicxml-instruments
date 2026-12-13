"""Unit tests for Phase 1 models and configurable logging."""

from __future__ import annotations

import importlib.metadata
import io
import logging

import pytest

from musicxml_instruments import (
    Clef,
    InstrumentFamily,
    InstrumentSpec,
    ResolvedInstrument,
    Transposition,
    __version__,
    configure_logging,
    get_logger,
)


def test_version_and_models():
    assert __version__ == "0.1.1"

    assert Clef.from_tuple(None) is None
    assert Clef.from_tuple(("", "2")) is None
    assert Clef.from_tuple(("G", "bad")) is None
    c = Clef.from_tuple(("G", "2"))
    assert c == Clef(sign="G", line=2)
    assert c.as_tuple() == ("G", "2")

    tr_concert = Transposition()
    assert tr_concert.is_transposing is False
    tr_horn = Transposition(diatonic=-4, chromatic=-7, fifths_shift=1)
    assert tr_horn.is_transposing is True
    tr_bass = Transposition(octave_change=-1)
    assert tr_bass.is_transposing is True

    spec = InstrumentSpec(
        key="violin",
        canonical_name="Violin",
        plural_name="Violins",
        abbreviation="Vln.",
        family=InstrumentFamily.BOWED_STRING,
        sound_id="strings.violin",
        midi_program=41,
        section_capable=True,
        section_name="Violins",
        section_sound_id="strings.group",
        section_midi_program=49,
        default_clef=Clef("G", 2),
    )
    resolved = ResolvedInstrument(
        spec=spec,
        display_name="Violin I",
        abbreviation="Vln. I",
        sound_id="strings.group",
        instrument_name="Violins",
        midi_program=49,
        transposition=tr_horn,
        is_unpitched=False,
        is_section=True,
        is_solo=False,
        keyless_notation=False,
    )
    assert resolved.diatonic == -4
    assert resolved.chromatic == -7
    assert resolved.octave_change == 0
    assert resolved.fifths_shift == 1
    assert resolved.is_transposing is True


def test_configure_logging_and_get_logger():
    assert get_logger().name == "musicxml_instruments"
    assert get_logger("musicxml_instruments").name == "musicxml_instruments"
    assert get_logger("parser").name == "musicxml_instruments.parser"
    assert get_logger("musicxml_instruments.catalog").name == "musicxml_instruments.catalog"

    buf1 = io.StringIO()
    logger = configure_logging("DEBUG", stream=buf1)
    logger.debug("hello debug")
    assert "hello debug" in buf1.getvalue()

    buf2 = io.StringIO()
    configure_logging(logging.WARNING, stream=buf2)
    logger.info("suppressed info")
    logger.warning("visible warn")
    out2 = buf2.getvalue()
    assert "suppressed info" not in out2
    assert "visible warn" in out2

    with pytest.raises(ValueError, match="Invalid log level"):
        configure_logging("TRACE")
    with pytest.raises(ValueError, match="Invalid log level"):
        configure_logging(True)


def test_package_distribution_metadata():
    meta = importlib.metadata.metadata("musicxml-instruments")
    assert meta["Version"] == __version__
    author_fields = f"{meta.get('Author', '')} {meta.get('Author-email', '')}"
    assert "Tomer Mayost" in author_fields
    assert "תומר מיוסט" in author_fields
    project_urls = meta.get_all("Project-URL") or []
    assert any("https://tomermayost.github.io/portfolio/" in u for u in project_urls)
