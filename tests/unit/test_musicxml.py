"""Unit tests for the MusicXML 4.0 score-part and transpose emitter."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from musicxml_instruments import (
    PITCHED_MIDI_CHANNELS,
    Transposition,
    apply_to_score_part,
    build_score_part,
    build_transpose_element,
    pitched_channel_for_index,
    resolve_instrument,
    sync_part_transpose,
)


def test_pitched_channel_skips_channel_10():
    assert 10 not in PITCHED_MIDI_CHANNELS
    assert [pitched_channel_for_index(i) for i in range(11)] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12]


def test_build_score_part_section_strings_and_unpitched():
    res_vln = resolve_instrument("Violin I", section_strings=True)
    sp = build_score_part("P1", res_vln, pitched_channel_index=0)
    assert sp.get("id") == "P1"
    assert sp.findtext("part-name") == "Violin I"
    assert sp.findtext("part-abbreviation") == "Vln. I"

    si = sp.find("score-instrument")
    assert si is not None
    assert [el.tag for el in si] == ["instrument-name", "instrument-sound", "ensemble"]
    assert si.findtext("instrument-name") == "Violins"
    assert si.findtext("instrument-sound") == "strings.group"
    assert sp.findtext("./midi-instrument/midi-channel") == "1"
    assert sp.findtext("./midi-instrument/midi-program") == "49"

    # Updating back to solo removes <ensemble/> and restores GM 41
    res_solo = resolve_instrument("Solo Violin", section_strings=True)
    apply_to_score_part(sp, res_solo, midi_channel=3)
    assert si.find("ensemble") is None
    assert si.findtext("instrument-name") == "Solo Violin"
    assert si.findtext("instrument-sound") == "strings.violin"
    assert sp.findtext("./midi-instrument/midi-channel") == "3"
    assert sp.findtext("./midi-instrument/midi-program") == "41"

    # Unpitched percussion sets channel 10 and strips <midi-program>
    res_sd = resolve_instrument("Snare Drum")
    apply_to_score_part(sp, res_sd)
    assert sp.findtext("./score-instrument/instrument-sound") == "drum.snare-drum"
    assert sp.findtext("./midi-instrument/midi-channel") == "10"
    assert sp.find("./midi-instrument/midi-program") is None


def test_apply_to_score_part_preserves_display_ordering():
    sp = ET.fromstring(
        '<score-part id="P2">'
        "<part-name>Old</part-name><part-name-display><display-text>Old</display-text></part-name-display>"
        '<midi-instrument id="P2-I1"><midi-channel>1</midi-channel></midi-instrument>'
        "</score-part>"
    )
    apply_to_score_part(sp, resolve_instrument("Horns in F"), pitched_channel_index=9)
    tags = [el.tag for el in sp]
    assert tags == ["part-name", "part-name-display", "part-abbreviation", "score-instrument", "midi-instrument"]
    assert sp.findtext("./midi-instrument/midi-channel") == "11"
    assert sp.findtext("./midi-instrument/midi-program") == "61"


def test_transpose_builder_and_sync_part_transpose():
    assert build_transpose_element(Transposition()) is None
    tr_el = build_transpose_element(Transposition(-1, -2, -1, 2))
    assert tr_el is not None
    assert (
        tr_el.findtext("diatonic"),
        tr_el.findtext("chromatic"),
        tr_el.findtext("octave-change"),
    ) == ("-1", "-2", "-1")

    assert sync_part_transpose(None, Transposition(-1, -2, 0, 2)) is False
    empty = ET.Element("part", id="P1")
    assert sync_part_transpose(empty, Transposition(-1, -2, 0, 2)) is False

    part = ET.fromstring(
        '<part id="P1"><measure number="1"><print/>'
        "<attributes><divisions>4</divisions><directive>Solo</directive></attributes>"
        "</measure></part>"
    )
    assert sync_part_transpose(part, Transposition(-4, -7, 0, 1)) is True
    attrs = part.find("./measure/attributes")
    assert [c.tag for c in attrs] == ["divisions", "transpose", "directive"]
    assert attrs.findtext("transpose/chromatic") == "-7"

    # Concert transposition clears <transpose>
    assert sync_part_transpose(part, Transposition()) is False
    assert part.find(".//transpose") is None

    # Measure without <attributes> inserts <attributes> right after <print>
    no_attr = ET.fromstring('<part id="P1"><measure number="1"><print/><note/></measure></part>')
    assert sync_part_transpose(no_attr, Transposition(0, 0, -1, 0)) is True
    assert [c.tag for c in no_attr.find("measure")] == ["print", "attributes", "note"]
    assert no_attr.findtext("./measure/attributes/transpose/octave-change") == "-1"

    # Minimal existing <score-part> with empty <midi-instrument> inserts <score-instrument> & <midi-channel>
    bare_sp = ET.fromstring('<score-part id="P9"><midi-instrument id="P9-I1"/></score-part>')
    apply_to_score_part(bare_sp, resolve_instrument("Flute"), pitched_channel_index=0)
    assert [el.tag for el in bare_sp] == ["part-name", "part-abbreviation", "score-instrument", "midi-instrument"]
    assert bare_sp.findtext("./midi-instrument/midi-channel") == "1"
    assert bare_sp.findtext("./midi-instrument/midi-program") == "74"
