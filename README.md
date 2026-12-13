# musicxml-instruments

[![CI](https://github.com/tomermayost/musicxml-instruments/actions/workflows/ci.yml/badge.svg)](https://github.com/tomermayost/musicxml-instruments/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

A clean-room MIT Python library with **zero runtime dependencies** for resolving score instrument labels into W3C MusicXML 4.0 `<instrument-sound>` identifiers, written-to-sounding transpositions, General MIDI 1 programs, part abbreviations, and Section Strings metadata.

## Features

- **Clean-room MIT implementation**: Built exclusively from the W3C MusicXML 4.0 specification (`sounds.xml`), General MIDI Level 1, and standard orchestration rules.
- **Zero runtime dependencies**: Pure Python 3.11+ standard library (`xml.etree.ElementTree`, `dataclasses`, `logging`, `re`) with PEP 561 `py.typed` marker.
- **Declarative single-source-of-truth catalog**: 99 instruments across all 8 families (`woodwind`, `brass`, `bowed_string`, `plucked_string`, `keyboard`, `pitched_percussion`, `unpitched_percussion`, `vocal`), including `keyless_notation=True` on Timpani.
- **Multilingual & plural-aware semantic parser**:
  - English singular/plural forms (`Flute` / `Flutes`, `Horn` / `Horns`, `Trumpet` / `Trumpets`, `Violin` / `Violins`, `Violoncello` / `Cellos`, etc.).
  - Standard Italian, German, and French orchestral terms (`Flauto`/`Flauti`, `Oboi`, `Clarinetti`, `Fagotti`, `Corno`/`Corni`, `Tromba`/`Trombe`, `Tromboni`, `Arpa`, `Violino`/`Violini`, `Viole`, `Violoncelli`/`Celli`, `Contrabassi`/`Kontrabass`, `Pauken`, `Timbales`).
  - Prefix and `in <Key>` transposition extraction even with part numbers (`Bb Clarinet 1`, `Horns in F`, `Clarinets 1, 2 in A`, `Trumpet I in C`, `Horns 1 & 2 in Eb`).
  - Clef-aware transposition (`Bb Bass Clarinet`, `Bb Trombone`, `Baritone` / `Euphonium` in Treble vs. Bass clef).
  - Combined staves (`Flute 1, 2 / Piccolo`) and Solo vs. Section disambiguation (`Solo Violin`, `Violoncello Solo`).
- **MusicXML 4.0 & MuseScore 4 Section Strings emission**:
  - Preserves printed `<part-name>` (`Violin I`, `Violin II`, `Viola`, `Violoncello`, `Contrabass`) while emitting canonical plural `<instrument-name>` (`Violins`, `Violas`, `Violoncellos`, `Contrabasses`), `<instrument-sound>strings.group</instrument-sound>`, `<ensemble/>` immediately after `<instrument-sound>`, `<midi-program>49</midi-program>`, and Contrabass `octave-change=-1`.
- **Configurable verbose logging**: `configure_logging(level=...)` on the `musicxml_instruments` logger, emitting explicit `WARNING` logs whenever an unrecognized instrument label falls back to `keyboard.piano`.

## Installation

```bash
pip install musicxml-instruments
```

## Quickstart

```python
from musicxml_instruments import (
    build_score_part,
    configure_logging,
    resolve_instrument,
    sync_part_transpose,
)

configure_logging("INFO")

horn = resolve_instrument("Horns 1 & 2 in Eb")
print(horn.sound_id)          # brass.french-horn
print(horn.chromatic)         # -9
print(horn.abbreviation)      # Hn. 1 & 2 in Eb

violin_section = resolve_instrument("Violin I", section_strings=True)
score_part = build_score_part("P1", violin_section, pitched_channel_index=0)
# Emits:
#   <part-name>Violin I</part-name>
#   <part-abbreviation>Vln. I</part-abbreviation>
#   <score-instrument id="P1-I1">
#     <instrument-name>Violins</instrument-name>
#     <instrument-sound>strings.group</instrument-sound>
#     <ensemble />
#   </score-instrument>
#   <midi-instrument id="P1-I1">
#     <midi-channel>1</midi-channel>
#     <midi-program>49</midi-program>
#   </midi-instrument>
```

## Development & Testing

```bash
pip install -e ".[dev]"
pytest
```

Integration tests under `tests/integration/` automatically detect a local `MuseScore4.exe` installation and skip cleanly on headless CI runners without MuseScore 4.

## License

[MIT License](LICENSE) — Copyright (c) 2026 **Tomer Mayost (תומר מיוסט)** · [Portfolio](https://tomermayost.github.io/portfolio/) · [GitHub](https://github.com/tomermayost)
