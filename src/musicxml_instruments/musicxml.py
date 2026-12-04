"""MusicXML 4.0 ``<score-part>``, ``<score-instrument>``, ``<midi-instrument>``, and ``<transpose>`` emitter."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Optional

from .logging_utils import get_logger
from .models import ResolvedInstrument, Transposition

log = get_logger(__name__)

PITCHED_MIDI_CHANNELS: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16)
_ATTR_AFTER_TRANSPOSE = frozenset({"directive", "measure-style"})


def pitched_channel_for_index(index: int) -> int:
    """Return a 1-based MIDI channel ``1..16`` skipping percussive channel ``10``."""
    return PITCHED_MIDI_CHANNELS[index % len(PITCHED_MIDI_CHANNELS)]


def apply_to_score_part(
    score_part: ET.Element,
    resolved: ResolvedInstrument,
    *,
    pitched_channel_index: int = 0,
    midi_channel: Optional[int] = None,
) -> ET.Element:
    """Populate/update ``<score-part>`` in-place according to MusicXML 4.0 element ordering."""
    part_id = score_part.get("id", "P1")

    pn = score_part.find("part-name")
    if pn is None:
        pn = ET.Element("part-name")
        score_part.insert(0, pn)
    pn.text = resolved.display_name

    for old_pa in list(score_part.findall("part-abbreviation")):
        score_part.remove(old_pa)
    pa = ET.Element("part-abbreviation")
    pa.text = resolved.abbreviation
    insert_pa_idx = list(score_part).index(pn) + 1
    children = list(score_part)
    if insert_pa_idx < len(children) and children[insert_pa_idx].tag == "part-name-display":
        insert_pa_idx += 1
    score_part.insert(insert_pa_idx, pa)

    si = score_part.find("score-instrument")
    if si is None:
        si = ET.Element("score-instrument", {"id": f"{part_id}-I1"})
        mi_existing = score_part.find("midi-instrument")
        if mi_existing is not None:
            score_part.insert(list(score_part).index(mi_existing), si)
        else:
            score_part.append(si)

    iname = si.find("instrument-name")
    if iname is None:
        iname = ET.Element("instrument-name")
        si.insert(0, iname)
    iname.text = resolved.instrument_name

    for stale_tag in ("ensemble", "solo"):
        for stale in list(si.findall(stale_tag)):
            si.remove(stale)

    isound = si.find("instrument-sound")
    if isound is None:
        isound = ET.Element("instrument-sound")
        sound_idx = list(si).index(iname) + 1
        si_children = list(si)
        if sound_idx < len(si_children) and si_children[sound_idx].tag == "instrument-abbreviation":
            sound_idx += 1
        si.insert(sound_idx, isound)
    isound.text = resolved.sound_id

    if resolved.is_section:
        ens_idx = list(si).index(isound) + 1
        si.insert(ens_idx, ET.Element("ensemble"))

    mi_el = score_part.find("midi-instrument")
    if mi_el is None:
        mi_el = ET.SubElement(score_part, "midi-instrument", {"id": f"{part_id}-I1"})

    ch = mi_el.find("midi-channel")
    if ch is None:
        ch = ET.Element("midi-channel")
        mi_el.insert(0, ch)
    if resolved.is_unpitched:
        ch.text = "10"
    elif midi_channel is not None:
        ch.text = str(midi_channel)
    elif resolved.midi_channel is not None:
        ch.text = str(resolved.midi_channel)
    else:
        ch.text = str(pitched_channel_for_index(pitched_channel_index))

    prog_el = mi_el.find("midi-program")
    if resolved.is_unpitched or resolved.midi_program <= 0:
        if prog_el is not None:
            mi_el.remove(prog_el)
    else:
        if prog_el is None:
            prog_el = ET.Element("midi-program")
            mi_el.insert(list(mi_el).index(ch) + 1, prog_el)
        prog_el.text = str(resolved.midi_program)

    log.debug(
        "Emitted <score-part id=%r>: part_name=%r abbr=%r inst_name=%r sound=%s section=%s ch=%s prog=%s",
        part_id,
        resolved.display_name,
        resolved.abbreviation,
        resolved.instrument_name,
        resolved.sound_id,
        resolved.is_section,
        ch.text,
        "none" if (resolved.is_unpitched or resolved.midi_program <= 0) else resolved.midi_program,
    )
    return score_part


def build_score_part(
    part_id: str,
    resolved: ResolvedInstrument,
    *,
    pitched_channel_index: int = 0,
    midi_channel: Optional[int] = None,
) -> ET.Element:
    """Create a fresh MusicXML 4.0 ``<score-part>`` element from ``resolved``."""
    sp = ET.Element("score-part", {"id": part_id})
    return apply_to_score_part(
        sp,
        resolved,
        pitched_channel_index=pitched_channel_index,
        midi_channel=midi_channel,
    )


def build_transpose_element(transposition: Transposition) -> Optional[ET.Element]:
    """Create a MusicXML 4.0 ``<transpose>`` element, or ``None`` for concert pitch."""
    if not transposition.is_transposing:
        return None
    tr = ET.Element("transpose")
    ET.SubElement(tr, "diatonic").text = str(transposition.diatonic)
    ET.SubElement(tr, "chromatic").text = str(transposition.chromatic)
    if transposition.octave_change != 0:
        ET.SubElement(tr, "octave-change").text = str(transposition.octave_change)
    return tr


def sync_part_transpose(
    part: Optional[ET.Element],
    transposition: Transposition,
) -> bool:
    """Write or clear ``<transpose>`` inside ``part``'s first measure ``<attributes>``."""
    if part is None:
        return False
    m1 = part.find("measure")
    if m1 is None:
        return False

    for attrs in list(m1.findall("attributes")):
        for old_tr in list(attrs.findall("transpose")):
            attrs.remove(old_tr)

    tr = build_transpose_element(transposition)
    if tr is None:
        return False

    attrs = m1.find("attributes")
    if attrs is None:
        attrs = ET.Element("attributes")
        ins_idx = 0
        for idx, ch in enumerate(list(m1)):
            if ch.tag == "print":
                ins_idx = idx + 1
            else:
                break
        m1.insert(ins_idx, attrs)

    pos = len(attrs)
    for idx, ch in enumerate(list(attrs)):
        if ch.tag in _ATTR_AFTER_TRANSPOSE:
            pos = idx
            break
    attrs.insert(pos, tr)
    log.debug(
        "Synced <transpose> on %s: diatonic=%d chromatic=%d octave=%d",
        part.get("id", "P1"),
        transposition.diatonic,
        transposition.chromatic,
        transposition.octave_change,
    )
    return True
