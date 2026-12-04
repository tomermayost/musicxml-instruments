"""Unit tests for the declarative MusicXML 4.0 instrument catalog."""

from __future__ import annotations

from musicxml_instruments import (
    CATALOG_BY_KEY,
    INSTRUMENT_CATALOG,
    InstrumentFamily,
    get_instrument,
    iter_instruments,
    known_alias_words,
)

_VALID_SOUND_PREFIXES = (
    "wind.",
    "brass.",
    "strings.",
    "pluck.",
    "keyboard.",
    "synth.",
    "pitched-percussion.",
    "drum.",
    "metal.",
    "wood.",
    "rattle.",
    "voice.",
)


def test_catalog_completeness_and_uniqueness():
    assert len(INSTRUMENT_CATALOG) >= 75
    keys = [spec.key for spec in INSTRUMENT_CATALOG]
    assert len(keys) == len(set(keys))
    assert set(CATALOG_BY_KEY.keys()) == set(keys)

    families_present = {spec.family for spec in INSTRUMENT_CATALOG}
    assert families_present == set(InstrumentFamily)

    for spec in INSTRUMENT_CATALOG:
        assert spec.sound_id.startswith(_VALID_SOUND_PREFIXES), spec
        if spec.unpitched:
            assert spec.midi_program == 0, spec
        else:
            assert 1 <= spec.midi_program <= 128, spec


def test_required_new_instruments_and_timpani_keyless_flag():
    required_keys = (
        "strings",
        "recorder",
        "harpsichord",
        "accordion",
        "mandolin",
        "ukulele",
        "banjo",
        "fiddle",
        "keyboard",
        "synthesizer",
    )
    for k in required_keys:
        spec = get_instrument(k)
        assert spec is not None, f"Missing {k}"

    timp = get_instrument("timpani")
    assert timp is not None
    assert timp.sound_id == "drum.timpani"
    assert timp.midi_program == 48
    assert timp.unpitched is False
    assert timp.keyless_notation is True

    assert len(iter_instruments()) == len(INSTRUMENT_CATALOG)
    assert all(s.family is InstrumentFamily.WOODWIND for s in iter_instruments(InstrumentFamily.WOODWIND))
    assert get_instrument("nonexistent_key") is None

    words = known_alias_words()
    assert {"flute", "clarinet", "timpani", "violin", "accordion", "fiddle"}.issubset(words)
    assert "set" not in words
    assert "kit" not in words
