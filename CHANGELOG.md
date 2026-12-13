# Changelog

All notable changes to `musicxml-instruments` are documented in this file.

## [0.1.1] - 2026-12-13

### Changed
- Added bilingual author attribution (`Tomer Mayost (תומר מיוסט)`) and official `Author` portfolio URL (`https://tomermayost.github.io/portfolio/`) to package metadata and documentation.

## [0.1.0] - 2026-12-04

### Added
- Initial clean-room MIT release with zero runtime dependencies and PEP 561 `py.typed` marker.
- Frozen data models (`InstrumentFamily`, `Clef`, `Transposition`, `InstrumentSpec`, `ResolvedInstrument`).
- Configurable `musicxml_instruments` logging via `configure_logging(level=...)` with explicit `WARNING` logs on unrecognized fallback labels.
- Declarative 99-instrument catalog (`catalog.py`) covering all 8 MusicXML families, English singular/plural names, Italian/German/French orchestral terms, and `keyless_notation=True` on Timpani.
- Unicode accidental normalization, OCR label cleanup, catalog-derived abbreviation/expansion (`Horns in F` -> `Hn. in F`, `Clarinets in B♭` -> `Cl. in B♭`), and quality predicates (`normalize.py`).
- Semantic parser (`parser.py`) supporting prefix and `in <Key>` transpositions with part numbers, clef-aware brass/woodwind transpositions, combined staves, and Solo vs. Section resolution.
- MusicXML 4.0 emitter (`musicxml.py`) with MuseScore 4-verified Section Strings support (`strings.group`, `<ensemble/>`, plural canonical `<instrument-name>`, GM 49, and Contrabass `octave-change=-1`).
