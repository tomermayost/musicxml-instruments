"""Integration test: verify MuseScore 4 imports MusicXML 4.0 orchestral parts and Section Strings cleanly."""

from __future__ import annotations

import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

from musicxml_instruments import (
    build_score_part,
    resolve_instrument,
    sync_part_transpose,
)

ROOT = Path(__file__).resolve().parents[2]
MUSESCORE_CANDIDATES = (
    Path(r"C:\Program Files\MuseScore 4\bin\MuseScore4.exe"),
    Path(r"C:\Program Files (x86)\MuseScore 4\bin\MuseScore4.exe"),
)

pytestmark = pytest.mark.integration


def _find_musescore() -> Path | None:
    for cand in MUSESCORE_CANDIDATES:
        if cand.is_file():
            return cand
    found = shutil.which("MuseScore4.exe") or shutil.which("mscore4") or shutil.which("musescore4")
    return Path(found) if found else None


def test_musescore4_imports_orchestral_sections_brass_and_solo_strings():
    ms_exe = _find_musescore()
    if ms_exe is None:
        pytest.skip("MuseScore 4 executable not found locally")

    out_dir = ROOT / "tmp" / "integration"
    out_dir.mkdir(parents=True, exist_ok=True)
    xml_path = out_dir / "orchestra_check.musicxml"
    mscz_path = out_dir / "orchestra_check.mscz"

    roster = [
        ("Flutes", ("G", "2"), False),
        ("Clarinets in B♭", ("G", "2"), False),
        ("Horns in F", ("G", "2"), False),
        ("Trumpets in B♭", ("G", "2"), False),
        ("Timpani", ("F", "4"), False),
        ("Violin I", ("G", "2"), True),
        ("Violin II", ("G", "2"), True),
        ("Viola", ("C", "3"), True),
        ("Violoncello", ("F", "4"), True),
        ("Contrabass", ("F", "4"), True),
        ("Solo Violin", ("G", "2"), True),
        ("Strings", ("G", "2"), False),
    ]

    score = ET.Element("score-partwise", version="4.0")
    part_list = ET.SubElement(score, "part-list")
    pitched_i = 0

    for idx, (label, clef_pair, sec_flag) in enumerate(roster, start=1):
        pid = f"P{idx}"
        res = resolve_instrument(label, clef=clef_pair, section_strings=sec_flag)
        part_list.append(build_score_part(pid, res, pitched_channel_index=pitched_i))
        if not res.is_unpitched:
            pitched_i += 1

        part = ET.SubElement(score, "part", id=pid)
        m1 = ET.SubElement(part, "measure", number="1")
        attrs = ET.SubElement(m1, "attributes")
        ET.SubElement(attrs, "divisions").text = "1"
        ET.SubElement(ET.SubElement(attrs, "key"), "fifths").text = "0"
        t = ET.SubElement(attrs, "time")
        ET.SubElement(t, "beats").text = "4"
        ET.SubElement(t, "beat-type").text = "4"
        c = ET.SubElement(attrs, "clef")
        ET.SubElement(c, "sign").text = clef_pair[0]
        ET.SubElement(c, "line").text = clef_pair[1]
        sync_part_transpose(part, res.transposition)
        note = ET.SubElement(m1, "note")
        ET.SubElement(note, "rest")
        ET.SubElement(note, "duration").text = "4"

    ET.indent(score)
    ET.ElementTree(score).write(xml_path, encoding="UTF-8", xml_declaration=True)
    subprocess.run([str(ms_exe), "-o", str(mscz_path), str(xml_path)], check=True)
    assert zipfile.is_zipfile(mscz_path)

    with zipfile.ZipFile(mscz_path) as z:
        mscx_name = next(n for n in z.namelist() if n.endswith(".mscx"))
        mscx_root = ET.fromstring(z.read(mscx_name))

    parts = mscx_root.findall("./Score/Part")
    assert len(parts) == len(roster)

    by_track = {p.findtext("trackName"): p.find("Instrument") for p in parts}
    assert all(inst.findtext("instrumentId") != "keyboard.piano" for inst in by_track.values())

    assert by_track["Flutes"].findtext("instrumentId") == "wind.flutes.flute"
    assert by_track["Clarinets in B♭"].findtext("instrumentId") == "wind.reed.clarinet.bflat"
    assert by_track["Clarinets in B♭"].findtext("transposeChromatic") == "-2"
    assert by_track["Horns in F"].findtext("instrumentId") == "brass.french-horn"
    assert by_track["Horns in F"].findtext("transposeChromatic") == "-7"
    assert by_track["Trumpets in B♭"].findtext("instrumentId") == "brass.trumpet.bflat"
    assert by_track["Trumpets in B♭"].findtext("transposeChromatic") == "-2"
    assert by_track["Timpani"].findtext("instrumentId") == "drum.timpani"

    for track, expected_id in (
        ("Violin I", "violins"),
        ("Violin II", "violins"),
        ("Viola", "violas"),
        ("Violoncello", "violoncellos"),
        ("Contrabass", "contrabasses"),
        ("Strings", "strings"),
    ):
        inst = by_track[track]
        assert inst.get("id") == expected_id
        assert inst.findtext("instrumentId") == "strings.group"
        assert inst.findtext("longName") == track
        progs = [ch.find("program").get("value") for ch in inst.findall("Channel") if ch.find("program") is not None]
        assert progs and progs[0] == "48"

    assert by_track["Contrabass"].findtext("transposeChromatic") == "-12"
    assert by_track["Solo Violin"].get("id") == "violin"
    assert by_track["Solo Violin"].findtext("instrumentId") == "strings.violin"
