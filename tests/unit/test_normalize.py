"""Unit tests for label normalization, OCR cleanup, abbreviation, expansion, and quality helpers."""

from __future__ import annotations

import pytest

from musicxml_instruments import (
    abbreviate_label,
    clean_ocr_label,
    expand_label,
    is_recognized_instrument_label,
    looks_abbreviated_label,
    looks_low_quality_label,
    normalize_accidentals,
)


def test_normalize_accidentals():
    assert normalize_accidentals("Clarinets   in B♭  /  F♯") == "Clarinets in Bb / F#"
    assert normalize_accidentals("B♮ Clarinet") == "B Clarinet"
    assert normalize_accidentals("") == ""


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Bup t 1", "Bb Trumpet 1"),
        ("E> Alto Clarinet", "Eb Alto Clarinet"),
        ("B. Bass Clarinet", "Bb Bass Clarinet"),
        ("B- Tenor Sax.", "Bb Tenor Sax."),
        ("F Baritone Sax.", "Eb Baritone Sax."),
        ("F Hlorn 2", "F Horn 2"),
        ("F HIorn 2", "F Horn 2"),
        ("FI. 1, 2 / Pice.", "Fl. 1, 2 / Picc."),
        ("B CI. 1", "Bb Cl. 1"),
        ("Pere. 2", "Perc. 2"),
        ("Perc.1", "Perc. 1"),
        ("B Tpt. 1 / B Crnt. 1", "Bb Tpt. 1 / Bb Cnt. 1"),
        ("E A. Sx. 1", "Eb A. Sax. 1"),
    ],
)
def test_clean_ocr_label(raw: str, expected: str):
    assert clean_ocr_label(raw) == expected


@pytest.mark.parametrize(
    "full_name,expected_abbr",
    [
        ("Horns in F", "Hn. in F"),
        ("Clarinets in B♭", "Cl. in B♭"),
        ("Trumpets in B♭", "Tpt. in B♭"),
        ("Flutes", "Fl."),
        ("Flute 1, 2 / Piccolo", "Fl. 1, 2 / Picc."),
        ("Oboe 1, 2", "Ob. 1, 2"),
        ("Bassoon", "Bsn."),
        ("Eb Alto Clarinet", "Eb A. Cl."),
        ("Bb Bass Clarinet", "Bb B. Cl."),
        ("Eb Baritone Saxophone", "Eb Bar. Sax."),
        ("French Horn 1, 3", "Hn. 1, 3"),
        ("C Bass Trombone", "C B. Tbn."),
        ("String Bass (optional)", "Str. Bass"),
        ("Mallet Percussion", "Mall. Perc."),
        ("Timpani", "Timp."),
        ("Percussion 1", "Perc. 1"),
        ("Snare Drum", "S.D."),
        ("Violin I", "Vln. I"),
        ("Viola", "Vla."),
        ("Violoncello", "Vc."),
        ("Contrabass", "Cb."),
        ("Harpsichord", "Hpd."),
        ("Accordion", "Acc."),
        ("Mandolin", "Mand."),
        ("Recorder", "Rec."),
        ("Strings", "Str."),
        ("", ""),
    ],
)
def test_abbreviate_label(full_name: str, expected_abbr: str):
    assert abbreviate_label(full_name) == expected_abbr


@pytest.mark.parametrize(
    "abbr,expected_full",
    [
        ("Fl. 1, 2 / Picc.", "Flute 1, 2 / Piccolo"),
        ("Ob. 1, 2", "Oboe 1, 2"),
        ("Bsn.", "Bassoon"),
        ("Bb Cl. 1", "Bb Clarinet 1"),
        ("Eb A. Sax. 1", "Eb Alto Sax. 1"),
        ("Bb T. Sax.", "Bb Tenor Sax."),
        ("Eb Bar. Sax.", "Eb Baritone Sax."),
        ("Bb Soprano Sax.", "Bb Soprano Saxophone"),
        ("Bb Tenor Sax.", "Bb Tenor Saxophone"),
        ("Eb Baritone Sax.", "Eb Baritone Saxophone"),
        ("Sax.", "Saxophone"),
        ("Bb Tpt. 1 / Bb Cnt. 1", "Bb Trumpet 1 / Bb Cornet 1"),
        ("F Hn. 1, 3", "F Horn 1, 3"),
        ("C Tbn. 1", "C Trombone 1"),
        ("C B. Tbn.", "C Bass Trombone"),
        ("C Bar.", "C Baritone"),
        ("C Bass.", "C Basses"),
        ("Str. Bass (opt.)", "String Bass (optional)"),
        ("Timp.", "Timpani"),
        ("Mall. Perc.", "Mallet Percussion"),
        ("Perc. 1", "Percussion 1"),
        ("Vln. I", "Violin I"),
        ("Vla.", "Viola"),
        ("Vc.", "Cello"),
        ("Cb.", "Contrabass"),
        ("", ""),
    ],
)
def test_expand_label(abbr: str, expected_full: str):
    assert expand_label(abbr) == expected_full


def test_label_quality_and_recognition_helpers():
    assert looks_abbreviated_label("Ob. 1, 2") is True
    assert looks_abbreviated_label("Hn. in F") is True
    assert looks_abbreviated_label("Oboe 1, 2") is False
    assert looks_abbreviated_label("") is False

    assert looks_low_quality_label("DG") is True
    assert looks_low_quality_label("Part 9") is True
    assert looks_low_quality_label("B2") is True
    assert looks_low_quality_label("Fl. 1") is False

    assert is_recognized_instrument_label("Violin I") is True
    assert is_recognized_instrument_label("Bb Clarinet 1") is True
    assert is_recognized_instrument_label("Horns in F") is True
    assert is_recognized_instrument_label("Recorder") is True
    assert is_recognized_instrument_label("Harpsichord") is True
    assert is_recognized_instrument_label("Accordion") is True
    assert is_recognized_instrument_label("Mandolin") is True
    assert is_recognized_instrument_label("Ukulele") is True
    assert is_recognized_instrument_label("Banjo") is True
    assert is_recognized_instrument_label("Fiddle") is True
    assert is_recognized_instrument_label("Strings") is True
    assert is_recognized_instrument_label("Keyboard") is True
    assert is_recognized_instrument_label("Synthesizer") is True
    assert is_recognized_instrument_label("Prélude.") is False
    assert is_recognized_instrument_label("Grand Sonata") is False
    assert is_recognized_instrument_label("Part 1") is False
    assert is_recognized_instrument_label("DG") is False
    assert is_recognized_instrument_label("Allegro") is False
    assert is_recognized_instrument_label("") is False
