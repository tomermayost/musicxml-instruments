"""Unicode accidental normalization, OCR label cleanup, abbreviation, expansion, and quality helpers."""

from __future__ import annotations

import re
from functools import lru_cache

from .catalog import (
    COMPOUND_ABBREV_SYNONYMS,
    COMPOUND_EXPAND_OVERRIDES,
    INSTRUMENT_CATALOG,
    known_alias_words,
)

HEADER_NON_INSTRUMENT_RE = re.compile(
    r"\b(?:suite|sonata|symphony|concerto|prelude|pr[eé]lude|etude|[eé]tude|opus|op\.|no\.|bwv|"
    r"k\.|kv|movement|overture|fantasy|fantasia|march|waltz|minuet|menuet|sarabande|"
    r"allemande|courante|gigue|air|allegro|andante|adagio|moderato|largo|presto|vivace|"
    r"lento|grave|maestoso)\b",
    re.IGNORECASE,
)

_SKIP_AUTO_ABBREV_WORDS: frozenset[str] = frozenset(
    {
        "bass",
        "basses",
        "drums",
        "drum",
        "toms",
        "tom",
        "sax",
        "synth",
        "mallet",
        "mallets",
        "cymbal",
        "cymbals",
        "pipe",
        "set",
        "kit",
        "pad",
        "tube",
        "cor",
        "vibes",
        "bells",
        "crotales",
        "chimes",
        "voice",
        "vocal",
        "vocals",
        "choir",
        "chorus",
        "singer",
        "singers",
        "strings",
        "piano",
    }
)

_SKIP_AUTO_EXPAND_ABBRS: frozenset[str] = frozenset({"Chimes", "Ch.", "Bass."})


def normalize_accidentals(text: str) -> str:
    """Normalize Unicode musical accidentals (``♭`` -> ``b``, ``♯`` -> ``#``) and collapse whitespace."""
    cleaned = (text or "").replace("♭", "b").replace("♯", "#").replace("♮", "")
    return re.sub(r"\s+", " ", cleaned).strip()


def clean_ocr_label(raw: str) -> str:
    """Normalize common OCR misreads in left-margin score instrument labels."""
    txt = re.sub(r"\s+", " ", raw or "").strip()
    txt = re.sub(r"^Bup\s*t\s*(\d+)", r"Bb Trumpet \1", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bH[lI]orn\b", "Horn", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bFI\.", "Fl.", txt)
    txt = re.sub(r"\bCI\.", "Cl.", txt)
    txt = re.sub(r"\bPice\.", "Picc.", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bPere\.", "Perc.", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bCrnt\.", "Cnt.", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bSx\.", "Sax.", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\bBs\.\s*Cl\.", "B. Cl.", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\b([A-Za-z]{2,5})\.(\d+)\b", r"\1. \2", txt)
    txt = re.sub(r"^E[>›»\-–\.]\s*", "Eb ", txt)
    txt = re.sub(r"^B[\.\-–i]\s+", "Bb ", txt)
    txt = re.sub(
        r"\bB\s+(Clarinet|Trumpet|Cornet|Tenor|Bass|Cl|Tpt|Cnt|Bs|B|T)(?=\b|\.)",
        r"Bb \1",
        txt,
    )
    txt = re.sub(r"\bE\s+(Alto|Baritone|Clarinet|A|B|Cl)(?=\b|\.)", r"Eb \1", txt)
    txt = re.sub(r"^F\s+(Baritone\s+Sax\.?|B\.\s*Sax\.?)", r"Eb \1", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*/\s*", " / ", txt)
    txt = re.sub(r"\s+", " ", txt)
    return txt.strip()


@lru_cache(maxsize=1)
def _abbrev_rules() -> tuple[tuple[re.Pattern[str], str], ...]:
    """Build longest-first abbreviation regex patterns derived from the catalog."""
    raw_pairs: dict[str, str] = {}

    for phrase, abbr in COMPOUND_ABBREV_SYNONYMS:
        raw_pairs[phrase.lower()] = abbr

    for spec in INSTRUMENT_CATALOG:
        if not spec.abbreviation:
            continue
        candidates = [spec.canonical_name, spec.plural_name, *spec.aliases]
        for phrase in candidates:
            low = phrase.lower().strip()
            if not low or low in _SKIP_AUTO_ABBREV_WORDS:
                continue
            if low not in raw_pairs:
                raw_pairs[low] = spec.abbreviation

    # Explicit common singular/plural forms handled safely across variants
    raw_pairs.setdefault("cymbals", "Cym.")
    raw_pairs.setdefault("cymbal", "Cym.")
    raw_pairs.setdefault("strings", "Str.")
    raw_pairs.setdefault("piano", "Pno.")
    raw_pairs.setdefault("pianos", "Pno.")
    raw_pairs.setdefault("voice", "Voc.")
    raw_pairs.setdefault("voices", "Voc.")

    # Sort longest multi-word phrases first so e.g. "English Horn" precedes "Horn"
    ordered = sorted(
        raw_pairs.items(),
        key=lambda kv: (-len(kv[0].split()), -len(kv[0])),
    )
    compiled: list[tuple[re.Pattern[str], str]] = []
    for phrase, abbr in ordered:
        escaped_parts = [re.escape(part) for part in phrase.split()]
        body = r"\s+".join(escaped_parts)
        if phrase.endswith("."):
            pat = rf"\b{body[:-2]}\.?(?=\s|$|/|,)"
        else:
            pat = rf"\b{body}\b"
        compiled.append((re.compile(pat, re.IGNORECASE), abbr))
    return tuple(compiled)


@lru_cache(maxsize=1)
def _expand_rules() -> tuple[tuple[re.Pattern[str], str], tuple[tuple[re.Pattern[str], str], ...]]:
    """Build combined and per-token expansion rules derived from the catalog."""
    entries: list[tuple[str, str, bool]] = []
    seen_pat: set[str] = set()

    def _abbr_to_regex(abbr: str, require_dot: bool = False) -> str:
        parts = [p for p in abbr.strip().split() if p]
        regex_parts: list[str] = []
        for idx, p in enumerate(parts):
            stem = p.rstrip(".")
            has_dot = p.endswith(".")
            if has_dot:
                dot_rx = r"\." if (require_dot and idx == len(parts) - 1) else r"\.?"
                regex_parts.append(re.escape(stem) + dot_rx)
            else:
                regex_parts.append(re.escape(p) + r"\.?")
        return r"\s*".join(regex_parts)

    for abbr, target in COMPOUND_EXPAND_OVERRIDES.items():
        require_dot = abbr == "Bass."
        pat = _abbr_to_regex(abbr, require_dot=require_dot)
        seen_pat.add(abbr.lower())
        entries.append((pat, target, require_dot))

    for spec in INSTRUMENT_CATALOG:
        for abbr in (spec.abbreviation, *spec.abbreviations):
            if not abbr or abbr in _SKIP_AUTO_EXPAND_ABBRS:
                continue
            stem_letters = abbr.replace(".", "").replace("-", "").replace(" ", "")
            if len(stem_letters) < 2:
                continue
            if abbr.lower() in seen_pat:
                continue
            seen_pat.add(abbr.lower())
            entries.append((_abbr_to_regex(abbr), spec.canonical_name, False))

    # Sort compound abbreviations before single-token ones
    entries.sort(key=lambda item: (-len(item[0].split(r"\s*")), -len(item[0])))
    combined = re.compile(
        r"\b(" + "|".join(pat for pat, _repl, _req in entries) + r")(?=\s|$|/|,)",
        re.IGNORECASE,
    )
    per_token = tuple((re.compile(f"^{pat}$", re.IGNORECASE), repl) for pat, repl, _req in entries)
    return combined, per_token


@lru_cache(maxsize=1)
def _full_word_instrument_re() -> re.Pattern[str]:
    full_words: set[str] = set()
    for spec in INSTRUMENT_CATALOG:
        for phrase in (spec.canonical_name, spec.plural_name):
            for tok in phrase.lower().replace("-", " ").split():
                clean_tok = tok.strip(".,()/").replace("'", "")
                if len(clean_tok) >= 4:
                    full_words.add(clean_tok)
    full_words.update({"cello", "celli", "vocals", "choir", "chorus", "fiddle", "synth"})
    ordered = sorted(full_words, key=len, reverse=True)
    return re.compile(r"\b(?:" + "|".join(re.escape(w) for w in ordered) + r")\b", re.IGNORECASE)


@lru_cache(maxsize=1)
def _known_instrument_word_re() -> re.Pattern[str]:
    words = sorted(known_alias_words(), key=len, reverse=True)
    return re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b", re.IGNORECASE)


def abbreviate_label(full_name: str) -> str:
    """Convert a full instrument label into a compact MusicXML ``<part-abbreviation>``.

    Preserves transposition suffixes and part numbers (e.g. ``'Horns in F'`` -> ``'Hn. in F'``,
    ``'Clarinets in B♭'`` -> ``'Cl. in B♭'``, ``'Flutes'`` -> ``'Fl.'``).
    """
    raw = (full_name or "").strip()
    if not raw:
        return ""
    txt = re.sub(r"\([^)]*\)", "", raw).strip()
    for pattern, repl in _abbrev_rules():
        txt = pattern.sub(repl, txt)
    txt = re.sub(r"\s+", " ", txt)
    txt = re.sub(r"\s*/\s*", " / ", txt)
    return txt.strip() or raw


def expand_label(label: str) -> str:
    """Expand standard abbreviated instrument names (e.g. ``'Ob. 1, 2'`` -> ``'Oboe 1, 2'``)."""
    raw = (label or "").strip()
    if not raw:
        return ""
    txt = re.sub(r"\s+", " ", raw).strip()
    txt = re.sub(r"\(opt\.?\)", "(optional)", txt, flags=re.IGNORECASE)

    combined, per_token = _expand_rules()

    def _replace_match(m: re.Match[str]) -> str:
        token = m.group(1)
        for rx, repl in per_token:
            if rx.match(token):
                return repl
        return token  # pragma: no cover

    txt = combined.sub(_replace_match, txt)
    txt = re.sub(r"\s+", " ", txt)
    txt = re.sub(r"\s*/\s*", " / ", txt)
    return txt.strip() or raw


def looks_abbreviated_label(label: str) -> bool:
    """Return True if ``label`` appears to use abbreviated tokens rather than full instrument words."""
    if not label:
        return False
    if _full_word_instrument_re().search(label):
        return False
    return "." in label or bool(
        re.search(
            r"\b(?:Mall|Str|Perc|Timp|Picc|Bsn|Cbsn|Ob|Fl|Cl|Tpt|Cnt|Flgh|Hn|Tbn|Euph|Bar|Tba|Vln|Vla|Vc|Cb|Rec|Hpd|Acc|Mand|Uke|Bjo|Fid|Kbd)\b",
            label,
            re.IGNORECASE,
        )
    )


def looks_low_quality_label(label: str) -> bool:
    """Return True if text looks garbled or generic (e.g. ``'DG'``, ``'B2'``, ``'Part 9'``)."""
    txt = normalize_accidentals(label)
    if not txt or re.match(r"^Part\s+\d+$", txt, re.IGNORECASE):
        return True
    if _known_instrument_word_re().search(txt):
        return False
    alpha_chars = sum(1 for ch in txt if ch.isalpha())
    return alpha_chars < 4


def is_recognized_instrument_label(label: str) -> bool:
    """Return True if ``label`` appears to denote a real catalog instrument rather than header/title text."""
    txt = normalize_accidentals(label)
    if not txt or looks_low_quality_label(txt):
        return False
    if HEADER_NON_INSTRUMENT_RE.search(txt):
        return False
    return bool(_known_instrument_word_re().search(txt))
