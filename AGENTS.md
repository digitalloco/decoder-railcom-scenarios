# decoder-railcom-scenarios -- Instructions for Coding Agents

Plain Markdown read by any coding agent. `CLAUDE.md` only imports
this file, for Claude Code.

## Project Summary

Scenarios for the RailCom replies of real DCC decoders,
and a Python runner with a driver per command station
(`docs/reference/controllers.md`). Start with `README.md`. The scenario format
is `docs/reference/scenario-format.md`; the requirement table is
`docs/reference/coverage.md`.

## Rules

- **The scenarios are the asset; the runner is an example harness.**
  Nothing in a scenario or a vectors line may name a command station:
  DCC bytes and RailCom bytes only. Everything station-specific lives
  in `src/decoder_railcom/drivers/`.
- **Nothing vendor-specific** beyond what a scenario needs to run.
  Results name a real decoder and its firmware and are not committed:
  `runs/` is git-ignored. Observations about one decoder go in a
  scenario's `notes` or in `coverage.md`'s U table as "one decoder",
  never with a maker, model or firmware version. No beta firmware
  versions and no links to private repositories.
- **No words that claim an approval** the project does not have:
  conformance, compliance, certification, validation (in that
  sense). The scenarios are a set of tests, nothing more.
- **A scenario that has run on hardware is frozen.** Change it only
  with the author's agreement, and run it again after the change.
- **Local settings in `decoder-railcom.toml`** (git-ignored). Keep
  `decoder-railcom.example.toml` generic. A profile fact (such as
  `cv28_bit4`) is stated only after it was read on the decoder.
- **Run-time dependencies: pyserial only.** Ask before adding any
  other library.
- **Bench evidence is practice, not the standard.** Findings are
  phrased as "consistent with" a reading; an ambiguous clause makes
  a step advisory. Each open point has a U id in `coverage.md`.
- **A scenario that writes a CV** captures the original first and
  puts it back with `always` steps.
- Conventional commits. Never push without a yes for that push.

## Quality Checks

```bash
make check       # ruff, mypy, pytest and the scenario validator
make generated   # after a scenario change: clause index, catalogue
make pdf         # only when a paper copy is wanted; not committed
npx markdownlint-cli2 "<file>"  # each edited Markdown file
```

The PDFs are git-ignored while the documents are a draft; the
area tables are in `docs/scenarios.md`, not the README.

## Conventions

British English. Spaced double hyphens ( -- ) in prose. Short
sentences, subject verb object, few pronouns. Tables fit A4 where
they can.
