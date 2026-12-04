"""Semantic MusicXML instrument label parser and transposition resolver."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Optional

from .catalog import CATALOG_BY_KEY, INSTRUMENT_CATALOG
from .logging_utils import get_logger
from .models import Clef, InstrumentFamily, InstrumentSpec, ResolvedInstrument, Transposition
from .normalize import abbreviate_label, expand_label, normalize_accidentals

log = get_logger(__name__)

_PLACEHOLDER_RE = re.compile(r"^(?:Part\s+\d+|P\d+)?$", re.IGNORECASE)
_SOLO_RE = re.compile(r"\bsolo\b", re.IGNORECASE)
_EXPLICIT_BC_RE = re.compile(r"\bb\.?\s*c\.?\b", re.IGNORECASE)
_GERMAN_CONTEXT_RE = re.compile(
    r"\b(?:klarinette|trompete|posaune|waldhorn|fl[oö]te|fagott|kontrabass)\b",
    re.IGNORECASE,
)

_EXPLICIT_PLURAL_BOWED_WORDS: frozenset[str] = frozenset(
    {
        "violins",
        "violini",
        "violinen",
        "violons",
        "violas",
        "viole",
        "bratschen",
        "violoncellos",
        "violoncelli",
        "cellos",
        "celli",
        "violoncelles",
        "contrabasses",
        "contrabbassi",
        "contrabassi",
        "kontrabasse",
        "kontrabässe",
        "contrebasses",
        "double basses",
        "string basses",
        "strings",
        "archi",
        "streicher",
        "cordes",
    }
)

_KEY_SUFFIX_RE = re.compile(
    r"\bin\s+(Bb|Eb|Ab|Db|Gb|F#|C#|[A-G](?:\s*-?\s*(?:flat|sharp))?|"
    r"Sib|Si\s*b|Mib|Mi\s*b|Lab|La\s*b|Reb|Re\s*b|Fa|Do|Re|La|Sol|Mi|Es)"
    r"(?=\s|$|/|,|\)|\.?$)",
    re.IGNORECASE,
)

_KEY_PREFIX_RE = re.compile(
    r"(?:^|\s)(Bb|Eb|Ab|Db|Gb|F#|C#|[A-G](?:\s*-?\s*(?:flat|sharp))?)(?!\.)(?=\s+[A-Za-z])",
    re.IGNORECASE,
)

_DESIGNATION_RE = re.compile(
    r"\b(\d+(?:\s*[,&\-]\s*\d+)*|[IVX]+)\b"
)

_KEY_ALIAS_MAP: dict[str, str] = {
    "bb": "Bb",
    "bflat": "Bb",
    "sib": "Bb",
    "eb": "Eb",
    "eflat": "Eb",
    "mib": "Eb",
    "es": "Eb",
    "ab": "Ab",
    "aflat": "Ab",
    "lab": "Ab",
    "db": "Db",
    "dflat": "Db",
    "reb": "Db",
    "gb": "Gb",
    "gflat": "Gb",
    "f#": "F#",
    "fsharp": "F#",
    "c#": "C#",
    "csharp": "C#",
    "f": "F",
    "fa": "F",
    "c": "C",
    "do": "C",
    "d": "D",
    "re": "D",
    "a": "A",
    "la": "A",
    "g": "G",
    "sol": "G",
    "e": "E",
    "mi": "E",
    "b": "B",
}

_DOTTED_ABBR_LOOKUP: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?:^|\s)s\.\s*d\.(?=\s|$|/)", re.IGNORECASE), "snare_drum"),
    (re.compile(r"(?:^|\s)b\.\s*d\.(?=\s|$|/)", re.IGNORECASE), "bass_drum"),
    (re.compile(r"(?:^|\s)t\.\s*-?\s*t\.(?=\s|$|/)", re.IGNORECASE), "tam_tam"),
    (re.compile(r"(?:^|\s)c\.\s*a\.(?=\s|$|/)", re.IGNORECASE), "english_horn"),
    (re.compile(r"(?:^|\s)h\.\s*h\.(?=\s|$|/)", re.IGNORECASE), "hi_hat"),
    (re.compile(r"(?:^|\s)w\.\s*b\.(?=\s|$|/)", re.IGNORECASE), "woodblock"),
    (re.compile(r"(?:^|\s)m\.\s*s\.(?=\s|$|/)", re.IGNORECASE), "mezzo_soprano"),
)

_FAMILY_MATCH_PRIORITY: dict[InstrumentFamily, int] = {
    InstrumentFamily.PITCHED_PERCUSSION: 5,
    InstrumentFamily.WOODWIND: 4,
    InstrumentFamily.BRASS: 4,
    InstrumentFamily.BOWED_STRING: 3,
    InstrumentFamily.PLUCKED_STRING: 3,
    InstrumentFamily.KEYBOARD: 3,
    InstrumentFamily.VOCAL: 2,
    InstrumentFamily.UNPITCHED_PERCUSSION: 1,
}


def _normalize_pitch_key_token(token: str, context: str) -> Optional[str]:
    compact = re.sub(r"[\s\-]+", "", normalize_accidentals(token)).lower()
    mapped = _KEY_ALIAS_MAP.get(compact)
    if mapped == "B" and _GERMAN_CONTEXT_RE.search(context):
        return "Bb"
    return mapped


def _extract_pitch_key(text: str) -> Optional[str]:
    """Extract a written transposition key (e.g. ``'Bb'``, ``'F'``, ``'A'``, ``'Eb'``, ``'C'``)."""
    norm = normalize_accidentals(text)
    if not norm:
        return None

    m_suf = _KEY_SUFFIX_RE.search(norm)
    if m_suf:
        return _normalize_pitch_key_token(m_suf.group(1), norm)

    m_pre = _KEY_PREFIX_RE.search(norm)
    if m_pre:
        return _normalize_pitch_key_token(m_pre.group(1), norm)

    return None


def _extract_part_designation(text: str) -> Optional[str]:
    """Extract part numbering or Roman numeral designation (e.g. ``'I'``, ``'1, 2'``, ``'1 & 2'``)."""
    norm = normalize_accidentals(text)
    stripped = _KEY_SUFFIX_RE.sub("", norm)
    stripped = _KEY_PREFIX_RE.sub(" ", stripped)
    matches = _DESIGNATION_RE.findall(stripped)
    for m in matches:
        candidate = re.sub(r"\s+", " ", m).strip()
        if candidate:
            return candidate
    return None


def _normalize_search_phrase(text: str) -> str:
    txt = normalize_accidentals(text).lower()
    txt = txt.replace("-", " ").replace("'", "")
    txt = re.sub(r"[^\w\s]", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


@lru_cache(maxsize=1)
def _compiled_phrase_index() -> tuple[tuple[re.Pattern[str], InstrumentSpec], ...]:
    """Build longest-phrase-first regex lookup table directly from ``INSTRUMENT_CATALOG``."""
    entries: list[tuple[int, int, int, str, InstrumentSpec]] = []
    seen: set[tuple[str, str]] = set()

    for spec in INSTRUMENT_CATALOG:
        phrases = (spec.canonical_name, spec.plural_name, *spec.aliases)
        for phrase in phrases:
            norm_phrase = _normalize_search_phrase(phrase)
            if not norm_phrase or (norm_phrase, spec.key) in seen:
                continue
            seen.add((norm_phrase, spec.key))
            words = norm_phrase.split()
            # Defer bare generic single-word "bass" below everything else so compound names win cleanly
            generic_penalty = -1 if norm_phrase in ("bass", "basses", "drums", "percussion") else 0
            entries.append(
                (
                    len(words),
                    generic_penalty,
                    _FAMILY_MATCH_PRIORITY.get(spec.family, 0),
                    norm_phrase,
                    spec,
                )
            )

    entries.sort(key=lambda item: (-item[0], -item[1], -item[2], -len(item[3])))
    return tuple(
        (re.compile(rf"\b{re.escape(norm_phrase)}\b"), spec)
        for _wc, _gp, _fp, norm_phrase, spec in entries
    )


def _match_single_segment(segment: str) -> Optional[InstrumentSpec]:
    """Match a single (non-slash-delimited) instrument segment against the catalog."""
    raw_norm = normalize_accidentals(segment)
    for rx, key in _DOTTED_ABBR_LOOKUP:
        if rx.search(raw_norm):
            return CATALOG_BY_KEY[key]

    expanded = expand_label(raw_norm)
    search_txt = _normalize_search_phrase(expanded)
    if not search_txt:
        return None

    for rx, spec in _compiled_phrase_index():
        if rx.search(search_txt):
            return spec

    # Standalone single-letter vocal abbreviations (e.g. "S.", "A.", "T.")
    compact = raw_norm.strip().rstrip(".").upper()
    if compact == "S":
        return CATALOG_BY_KEY["soprano"]
    if compact == "A":
        return CATALOG_BY_KEY["alto"]
    if compact == "T":
        return CATALOG_BY_KEY["tenor"]
    return None


def _is_explicit_plural_bowed(text: str) -> bool:
    norm = _normalize_search_phrase(text)
    return any(re.search(rf"\b{re.escape(w)}\b", norm) for w in _EXPLICIT_PLURAL_BOWED_WORDS)


def _resolve_transposition_and_sound(
    spec: InstrumentSpec,
    *,
    written_key: Optional[str],
    clef_obj: Optional[Clef],
    segment_text: str,
) -> tuple[str, Transposition]:
    """Compute effective ``(sound_id, Transposition)`` considering key variants and clef rules."""
    sound_id = spec.sound_id
    tr = spec.transposition

    if written_key:
        for key_tok, var_sound, var_tr in spec.key_variants:
            if key_tok.lower() == written_key.lower():
                sound_id = var_sound
                tr = var_tr
                break

    clef_tuple = clef_obj.as_tuple() if clef_obj is not None else None

    if spec.key == "bass_clarinet":
        oct_chg = 0 if clef_tuple == ("F", "4") else -1
        tr = Transposition(
            diatonic=tr.diatonic,
            chromatic=tr.chromatic,
            octave_change=oct_chg,
            fifths_shift=tr.fifths_shift,
        )
    elif spec.key == "trombone":
        if written_key == "Bb" and clef_tuple == ("G", "2"):
            tr = Transposition(diatonic=-1, chromatic=-2, octave_change=-1, fifths_shift=2)
        else:
            tr = Transposition()
    elif spec.key in ("baritone", "euphonium"):
        explicit_c = written_key == "C" or bool(_EXPLICIT_BC_RE.search(segment_text))
        if clef_tuple == ("G", "2") and not explicit_c:
            tr = Transposition(diatonic=-1, chromatic=-2, octave_change=-1, fifths_shift=2)
        else:
            tr = Transposition()

    return sound_id, tr


def _resolve_internal(
    name: str,
    *,
    clef: Optional[Clef | tuple[str, str | int]] = None,
    section_strings: bool = False,
    abbreviation: Optional[str] = None,
    warn_on_fallback: bool = True,
) -> ResolvedInstrument:
    raw = re.sub(r"\s+", " ", (name or "")).strip()
    clef_obj = clef if isinstance(clef, Clef) else Clef.from_tuple(clef)

    if not raw:
        piano = CATALOG_BY_KEY["piano"]
        log.debug("Empty instrument label; defaulting to %s", piano.sound_id)
        return ResolvedInstrument(
            spec=piano,
            display_name="",
            abbreviation=abbreviation.strip() if abbreviation else "",
            sound_id=piano.sound_id,
            instrument_name=piano.canonical_name,
            midi_program=piano.midi_program,
            transposition=piano.transposition,
            is_unpitched=False,
            is_section=False,
            is_solo=False,
            keyless_notation=False,
            is_fallback_sound=True,
        )

    segments = [seg.strip() for seg in raw.split("/") if seg.strip()]
    matched_spec: Optional[InstrumentSpec] = None
    matched_segment = raw
    for seg in segments:
        spec = _match_single_segment(seg)
        if spec is not None:
            matched_spec = spec
            matched_segment = seg
            break
    if matched_spec is None and len(segments) > 1:
        matched_spec = _match_single_segment(raw)
        matched_segment = raw

    is_solo = bool(_SOLO_RE.search(raw))
    written_key = _extract_pitch_key(matched_segment)
    part_designation = _extract_part_designation(matched_segment)
    abbr = (
        abbreviation.strip()
        if (abbreviation and abbreviation.strip())
        else abbreviate_label(raw)
    )

    if matched_spec is None:
        piano = CATALOG_BY_KEY["piano"]
        is_placeholder = bool(_PLACEHOLDER_RE.match(normalize_accidentals(raw)))
        if warn_on_fallback:
            if is_placeholder:
                log.debug(
                    "Placeholder instrument label %r resolved to fallback %s (GM %d)",
                    raw,
                    piano.sound_id,
                    piano.midi_program,
                )
            else:
                log.warning(
                    "Unrecognized instrument label %r; falling back to %s (GM %d)",
                    raw,
                    piano.sound_id,
                    piano.midi_program,
                )
        return ResolvedInstrument(
            spec=piano,
            display_name=raw,
            abbreviation=abbr or raw,
            sound_id=piano.sound_id,
            instrument_name=raw,
            midi_program=piano.midi_program,
            transposition=piano.transposition,
            is_unpitched=False,
            is_section=False,
            is_solo=is_solo,
            keyless_notation=False,
            is_fallback_sound=True,
            written_key=written_key,
            part_designation=part_designation,
        )

    sound_id, transposition = _resolve_transposition_and_sound(
        matched_spec,
        written_key=written_key,
        clef_obj=clef_obj,
        segment_text=matched_segment,
    )

    is_plural_bowed = (
        matched_spec.family == InstrumentFamily.BOWED_STRING
        and _is_explicit_plural_bowed(matched_segment)
    )
    is_section = (
        matched_spec.section_capable
        and not is_solo
        and (matched_spec.key == "strings" or section_strings or is_plural_bowed)
    )

    if is_section and matched_spec.section_sound_id:
        eff_sound = matched_spec.section_sound_id
        eff_inst_name = matched_spec.section_name or matched_spec.plural_name
        eff_prog = matched_spec.section_midi_program or matched_spec.midi_program
    else:
        eff_sound = sound_id
        eff_inst_name = raw
        eff_prog = matched_spec.midi_program

    midi_channel = 10 if matched_spec.unpitched else None

    log.debug(
        "Resolved %r -> key=%s sound=%s inst_name=%r prog=%d section=%s solo=%s key=%s tr=(%d,%d,%d)",
        raw,
        matched_spec.key,
        eff_sound,
        eff_inst_name,
        eff_prog,
        is_section,
        is_solo,
        written_key,
        transposition.diatonic,
        transposition.chromatic,
        transposition.octave_change,
    )

    return ResolvedInstrument(
        spec=matched_spec,
        display_name=raw,
        abbreviation=abbr or matched_spec.abbreviation or raw,
        sound_id=eff_sound,
        instrument_name=eff_inst_name,
        midi_program=eff_prog,
        transposition=transposition,
        is_unpitched=matched_spec.unpitched,
        is_section=is_section,
        is_solo=is_solo,
        keyless_notation=matched_spec.keyless_notation,
        is_fallback_sound=False,
        written_key=written_key,
        part_designation=part_designation,
        midi_channel=midi_channel,
    )


def resolve_instrument(
    name: str,
    *,
    clef: Optional[Clef | tuple[str, str | int]] = None,
    section_strings: bool = False,
    abbreviation: Optional[str] = None,
) -> ResolvedInstrument:
    """Resolve an instrument score label into MusicXML 4.0 sound, transposition, MIDI, and section metadata."""
    return _resolve_internal(
        name,
        clef=clef,
        section_strings=section_strings,
        abbreviation=abbreviation,
        warn_on_fallback=True,
    )


def is_unpitched_percussion_label(name: str) -> bool:
    """Return True only when ``name`` denotes unpitched Channel-10 percussion (not Timpani/Mallets)."""
    if not (name or "").strip():
        return False
    resolved = _resolve_internal(name, warn_on_fallback=False)
    return resolved.is_unpitched
