# What the Verdicts Mean

A run gives every step one verdict. Only `FAIL` says that the reply
did not match what the scenario expects from a mandatory clause. The
others say that the decoder does not have a feature, that the
harness could not test something, or that a clause is unclear.

The scenarios are in development and RailCommunity has not approved
them. A `FAIL` does not show that the decoder breaks the standard:
the cause may be an error in the scenario, a misreading of the
standard, or a harness fault. Each `FAIL` is a point to check, by the
decoder maker and by the author of the scenario, against the German
text of the standard.

| Verdict | Meaning | Counts against the decoder? |
| ------- | ------- | --------------------------- |
| `PASS` | The reply matched what the cited clause requires | No |
| `FAIL` | A mandatory step: the reply did not match a clause that leaves no choice | Yes, as a point to check (see above) |
| `ERROR` | The station refused the packet, or reported no cutout for it: a bench problem, not the decoder | No, but the run exits with status 1 until the bench is fixed |
| `DEVIATION` | An advisory step: the reply differs from the clause's "should" (soll) | No; recorded for the maker to read |
| `ABSENT` | An optional step: the decoder does not offer the feature (kann) | No |
| `NO_REPLY` | Bytes were expected and every cutout in the window was silent, on a step of any level | No |
| `NOT_RUN` | The step was skipped: an earlier step it builds on did not pass, an earlier check showed it had nothing to do (such as a restore of a CV that still holds its original value), a value could not be read first, the decoder profile does not state a fact the scenario needs, or the run was interrupted | No |

A scenario with `status` tentative records which reading of an
unclear clause the decoder follows. Its tentative steps are `PASS`,
`DEVIATION`, `ABSENT` or `NO_REPLY`, and the log lists them under
"readings observed". No reading is a fault, because the clause can be
read more than one way (`reference/coverage.md`, "Points where the standard is
unclear").

The exit status of a run is 0 when no step failed, 1 on a `FAIL`, an
`ERROR` or a mandatory invariant finding, 2 when a scenario or the
configuration does not load, and 130 after Ctrl-C. An invariant is a
rule every cutout must keep whatever the step was for, such as valid
4/8 codes; a finding is a cutout that breaks one
(`reference/scenario-format.md`, "Invariants").

The summary at the end of a run lists every mandatory failure with
the clause it cites, the packet sent and what was seen. The log file
in the run folder has every step, every cutout in each window and
the feature table.

This is a set of tests, not an approval of any kind. The scenarios are one
engineer's reading of the standards (README, the disclaimer at the
top). A `FAIL` is a reason to read the clause, not a ruling.
