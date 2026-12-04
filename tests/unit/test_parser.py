"""Unit tests for semantic instrument resolution, transposition inference, multilingual terms, and section logic."""

from __future__ import annotations

import logging

import pytest

from musicxml_instruments import (
    INSTRUMENT_CATALOG,
    Clef,
    Transposition,
    is_unpitched_percussion_label,
    resolve_instrument,
)


def test_every_catalog_canonical_and_plural_name_resolves():
    for spec in INSTRUMENT_CATALOG:
        res_s = resolve_instrument(spec.canonical_name)
        assert res_s.spec.key == spec.key, f"Failed canonical {spec.canonical_name!r}"
        assert res_s.is_fallback_sound is False

        res_p = resolve_instrument(spec.plural_name)
        assert res_p.spec.key == spec.key, f"Failed plural {spec.plural_name!r}"
        assert res_p.is_fallback_sound is False


@pytest.mark.parametrize(
    "name,clef,expected_sound,expected_tr,expected_prog",
    [
        # Plural brass/woodwinds & `in X` transposition extraction with intervening numbers
        ("Flutes", None, "wind.flutes.flute", Transposition(), 74),
        ("Flute 1, 2 / Piccolo", None, "wind.flutes.flute", Transposition(), 74),
        ("Clarinets in B♭", None, "wind.reed.clarinet.bflat", Transposition(-1, -2, 0, 2), 72),
        ("Clarinets 1, 2 in A", None, "wind.reed.clarinet.a", Transposition(-2, -3, 0, -3), 72),
        ("Horns in F", None, "brass.french-horn", Transposition(-4, -7, 0, 1), 61),
        ("Horns 1 & 2 in Eb", None, "brass.french-horn", Transposition(-5, -9, 0, 3), 61),
        ("Trumpets in B♭", None, "brass.trumpet.bflat", Transposition(-1, -2, 0, 2), 57),
        ("Trumpet I in C", None, "brass.trumpet.c", Transposition(), 57),
        ("Eb Alto Horn", None, "brass.alto-horn", Transposition(-5, -9, 0, 3), 61),
        ("D Trumpet", None, "brass.trumpet.d", Transposition(1, 2, 0, -2), 57),
        ("Eb Trumpet", None, "brass.trumpet", Transposition(2, 3, 0, 3), 57),
        ("A Trumpet", None, "brass.trumpet", Transposition(-2, -3, 0, -3), 57),
        ("Bb Cornet 1", None, "brass.cornet", Transposition(-1, -2, 0, 2), 57),
        ("Bb Trumpet 1 / Bb Cornet 1", None, "brass.trumpet.bflat", Transposition(-1, -2, 0, 2), 57),
        ("Flugelhorn", None, "brass.flugelhorn", Transposition(-1, -2, 0, 2), 57),
        ("Bb Soprano Sax.", None, "wind.reed.saxophone.soprano", Transposition(-1, -2, 0, 2), 65),
        ("Eb Alto Sax. 1", None, "wind.reed.saxophone.alto", Transposition(-5, -9, 0, 3), 66),
        ("Bb Tenor Sax.", None, "wind.reed.saxophone.tenor", Transposition(-1, -2, -1, 2), 67),
        ("Eb Baritone Sax.", None, "wind.reed.saxophone.baritone", Transposition(-5, -9, -1, 3), 68),
        ("Saxophone", None, "wind.reed.saxophone.alto", Transposition(-5, -9, 0, 3), 66),
        ("Sax.", None, "wind.reed.saxophone.alto", Transposition(-5, -9, 0, 3), 66),
        ("C Basses", ("F", "4"), "brass.tuba", Transposition(), 59),
        # Clef-aware transpositions
        ("Bb Bass Clarinet", ("G", "2"), "wind.reed.clarinet.bass", Transposition(-1, -2, -1, 2), 72),
        ("Bb Bass Clarinet", ("F", "4"), "wind.reed.clarinet.bass", Transposition(-1, -2, 0, 2), 72),
        ("Bb Contrabass Clarinet", None, "wind.reed.clarinet.contrabass", Transposition(-1, -2, -2, 2), 72),
        ("Eb Contrabass Clarinet", None, "wind.reed.clarinet.contrabass", Transposition(-5, -9, -1, 3), 72),
        ("Bb Trombone", ("G", "2"), "brass.trombone", Transposition(-1, -2, -1, 2), 58),
        ("Bb Trombone", ("F", "4"), "brass.trombone", Transposition(), 58),
        ("Bb Baritone", ("G", "2"), "brass.euphonium", Transposition(-1, -2, -1, 2), 58),
        ("BARITONE", ("G", "2"), "brass.euphonium", Transposition(-1, -2, -1, 2), 58),
        ("Baritone", ("F", "4"), "brass.euphonium", Transposition(), 58),
        ("C Baritone", ("G", "2"), "brass.euphonium", Transposition(), 58),
        ("Baritone B.C.", ("G", "2"), "brass.euphonium", Transposition(), 58),
        # Multilingual orchestral names
        ("Flauti", None, "wind.flutes.flute", Transposition(), 74),
        ("Flöte", None, "wind.flutes.flute", Transposition(), 74),
        ("Flûte", None, "wind.flutes.flute", Transposition(), 74),
        ("Oboi", None, "wind.reed.oboe", Transposition(), 69),
        ("Clarinetti in Sib", None, "wind.reed.clarinet.bflat", Transposition(-1, -2, 0, 2), 72),
        ("Klarinette in B", None, "wind.reed.clarinet.bflat", Transposition(-1, -2, 0, 2), 72),
        ("Fagotti", None, "wind.reed.bassoon", Transposition(), 71),
        ("Corni in Fa", None, "brass.french-horn", Transposition(-4, -7, 0, 1), 61),
        ("Trombe in Sib", None, "brass.trumpet.bflat", Transposition(-1, -2, 0, 2), 57),
        ("Tromboni", None, "brass.trombone", Transposition(), 58),
        ("Arpa", None, "pluck.harp", Transposition(), 47),
        ("Pauken", None, "drum.timpani", Transposition(), 48),
        # Previously missing instruments
        ("Recorder", None, "wind.flutes.recorder", Transposition(), 75),
        ("Harpsichord", None, "keyboard.harpsichord", Transposition(), 7),
        ("Accordion", None, "keyboard.accordion", Transposition(), 22),
        ("Mandolin", None, "pluck.mandolin", Transposition(), 26),
        ("Ukulele", None, "pluck.ukulele", Transposition(), 25),
        ("Banjo", None, "pluck.banjo", Transposition(), 106),
        ("Fiddle", None, "strings.fiddle", Transposition(), 111),
        ("Keyboard", None, "keyboard.piano", Transposition(), 1),
        ("Synthesizer", None, "synth.pad", Transposition(), 89),
        # Dotted abbreviations & vocal single letters
        ("E. Hn.", None, "wind.reed.english-horn", Transposition(-4, -7, 0, 1), 70),
        ("C.A.", None, "wind.reed.english-horn", Transposition(-4, -7, 0, 1), 70),
        ("S.D.", None, "drum.snare-drum", Transposition(), 0),
        ("B.D.", None, "drum.bass-drum", Transposition(), 0),
        ("T.-t.", None, "metal.tamtam", Transposition(), 0),
        ("S.", None, "voice.soprano", Transposition(), 53),
        ("A.", None, "voice.alto", Transposition(), 53),
        ("T.", None, "voice.tenor", Transposition(), 53),
    ],
)
def test_resolve_instrument_profiles_and_transpositions(name, clef, expected_sound, expected_tr, expected_prog):
    res = resolve_instrument(name, clef=Clef.from_tuple(clef))
    assert res.sound_id == expected_sound
    assert res.transposition == expected_tr
    assert res.midi_program == expected_prog
    assert res.is_fallback_sound is False


def test_section_strings_vs_solo_and_contrabass():
    # Default section_strings=False keeps singular bowed strings as Solo
    vln_solo_mode = resolve_instrument("Violin I")
    assert vln_solo_mode.is_section is False
    assert vln_solo_mode.sound_id == "strings.violin"
    assert vln_solo_mode.instrument_name == "Violin I"
    assert vln_solo_mode.midi_program == 41

    # section_strings=True emits strings.group + plural canonical instrument-name + GM 49 + preserved part-name
    for label, exp_inst_name, exp_abbr, exp_oct in (
        ("Violin I", "Violins", "Vln. I", 0),
        ("Violin II", "Violins", "Vln. II", 0),
        ("Viola", "Violas", "Vla.", 0),
        ("Violoncello", "Violoncellos", "Vc.", 0),
        ("Contrabass", "Contrabasses", "Cb.", -1),
        ("Strings", "Strings", "Str.", 0),
    ):
        res = resolve_instrument(label, section_strings=True)
        assert res.is_section is True
        assert res.sound_id == "strings.group"
        assert res.instrument_name == exp_inst_name
        assert res.display_name == label
        assert res.abbreviation == exp_abbr
        assert res.midi_program == 49
        assert res.octave_change == exp_oct

    # Explicit plural bowed strings resolve as section even when section_strings=False
    for plural_lbl, exp_name in (
        ("Violins", "Violins"),
        ("Violas", "Violas"),
        ("Cellos", "Violoncellos"),
        ("Contrabasses", "Contrabasses"),
        ("Strings", "Strings"),
        ("Violoncello", "Violoncello"),  # control: singular stays solo below
    ):
        res = resolve_instrument(plural_lbl, section_strings=False)
        if plural_lbl == "Violoncello":
            assert res.is_section is False
            assert res.sound_id == "strings.cello"
        else:
            assert res.is_section is True
            assert res.sound_id == "strings.group"
            assert res.instrument_name == exp_name
            assert res.midi_program == 49

    # Explicit "Solo" always overrides section_strings=True
    for solo_lbl, exp_sound, exp_prog in (
        ("Solo Violin", "strings.violin", 41),
        ("Violoncello Solo", "strings.cello", 43),
        ("Viola Solo", "strings.viola", 42),
    ):
        res = resolve_instrument(solo_lbl, section_strings=True)
        assert res.is_solo is True
        assert res.is_section is False
        assert res.sound_id == exp_sound
        assert res.midi_program == exp_prog

    # Lone wind-band String Bass stays solo strings.contrabass GM 44
    str_bass = resolve_instrument("String Bass (optional)", section_strings=False)
    assert str_bass.is_section is False
    assert str_bass.sound_id == "strings.contrabass"
    assert str_bass.midi_program == 44
    assert str_bass.octave_change == -1


def test_timpani_keyless_and_unpitched_percussion_predicate():
    timp = resolve_instrument("Timpani")
    assert timp.sound_id == "drum.timpani"
    assert timp.midi_program == 48
    assert timp.keyless_notation is True
    assert timp.is_unpitched is False

    assert is_unpitched_percussion_label("Percussion 1") is True
    assert is_unpitched_percussion_label("Snare Drum") is True
    assert is_unpitched_percussion_label("Bass Drum") is True
    assert is_unpitched_percussion_label("Crash Cymbals") is True
    assert is_unpitched_percussion_label("Tam-tam") is True
    assert is_unpitched_percussion_label("Timpani") is False
    assert is_unpitched_percussion_label("Mallet Percussion") is False
    assert is_unpitched_percussion_label("Steel Drums") is False
    assert is_unpitched_percussion_label("Flute") is False
    assert is_unpitched_percussion_label("") is False


def test_fallback_warning_behavior(caplog):
    # Unrecognized real-looking text logs a WARNING and sets is_fallback_sound=True
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="musicxml_instruments"):
        unk = resolve_instrument("Unknown Mystery Instrument")
    assert unk.is_fallback_sound is True
    assert unk.sound_id == "keyboard.piano"
    assert unk.midi_program == 1
    assert any("Unrecognized instrument label" in rec.message for rec in caplog.records)

    # Genuine Piano and Part N / empty placeholders MUST NOT log WARNING
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="musicxml_instruments"):
        pno = resolve_instrument("Piano")
        kbd = resolve_instrument("Keyboard")
        part_n = resolve_instrument("Part 3")
        empty = resolve_instrument("")
    assert caplog.records == []
    assert pno.is_fallback_sound is False
    assert kbd.is_fallback_sound is False
    assert part_n.is_fallback_sound is True
    assert empty.is_fallback_sound is True


def test_part_designation_and_slash_fallback_edge_cases():
    res_cl = resolve_instrument("Clarinets 1, 2 in A")
    assert res_cl.written_key == "A"
    assert res_cl.part_designation == "1, 2"

    res_hn = resolve_instrument("Horns 1 & 2 in Eb")
    assert res_hn.written_key == "Eb"
    assert res_hn.part_designation == "1 & 2"

    res_tpt = resolve_instrument("Trumpet I in C")
    assert res_tpt.written_key == "C"
    assert res_tpt.part_designation == "I"

    res_slash = resolve_instrument("Foo / Piccolo")
    assert res_slash.spec.key == "piccolo"

    res_empty_seg = resolve_instrument(" / ")
    assert res_empty_seg.is_fallback_sound is True
