# Licensing notice

Copyright (c) 2026 Phil Claridge

This repository carries two licences. Both are meant to be wide
enough to allow commercial use, for example by a decoder maker in
its own test set.

## Scenarios and documentation: CC BY 4.0

The files under `scenarios/` and `docs/`, `README.md` and this file
are licensed under the Creative Commons Attribution 4.0
International licence (CC BY 4.0). You may copy, redistribute and
adapt them for any purpose, including commercial use, provided you
give appropriate credit. Licence text:
<https://creativecommons.org/licenses/by/4.0/>

Suggested credit: "Decoder RailCom Scenarios, Phil Claridge
(digitalloco), <https://github.com/digitalloco/decoder-railcom-scenarios>,
CC BY 4.0".

## Code and configuration: MIT

Every other file is code or configuration: the files under `src/`,
`tests/` and `schema/`, `run_scenarios.py`, `pyproject.toml`, the
`Makefile`, `decoder-railcom.example.toml` and the files under
`.github/`. They are licensed under the MIT licence, whose text is
in [LICENCE](LICENCE).

## Third-party material not covered by these licences

The RailCommunity standards RCN-211, -212, -213, -214, -217, -218
and -225 are copyright RailCommunity - Verband der Hersteller
Digitaler Modellbahnprodukte e.V. They are not reproduced in this
repository. Clause numbers are cited as pointers and requirements
are paraphrased in a few English words; the German text at
<https://normen.railcommunity.de/> is the authority. The licences
above cover this repository's own text and code only.

"RailCom" is a trade mark of Lenz Elektronik GmbH, used here only to
name the protocol.

## The output of a run

The files a run writes (the log, `results.json`, `vectors.jsonl`)
belong to whoever made the run. They repeat step names and clause
references from the scenarios; no condition of the licences above
applies to them, and they may be used and published without credit.

## Contributions

Contributions of tests are welcome, either as a simple email ("could
you write a test for ...") or as an updated or new scenario JSON
file. A contribution is accepted under the same licences: CC BY 4.0
for a scenario or documentation, MIT for code.
