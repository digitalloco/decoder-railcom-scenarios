# Output Formats

Each run writes a folder `runs/<date>-<time>-<maker>-<model>/` with
three files: `log.txt`, every step and cutout as the console would
show them; `vectors.jsonl`, which keeps every cutout the run saw as a
request/reply pair and holds nothing that depends on the command
station used, and `results.json`, the full record of the run with
its verdicts and the controller that ran it. `runs/latest.txt` names
the newest run folder. `runs/` is git-ignored;
results name a real decoder and are not committed.

## results.json

One JSON object, `"format": "decoder-railcom-scenarios/12"`.

| Field | Content |
| ----- | ------- |
| `date` | Start of the run, ISO 8601 with the offset |
| `decoder` | `maker`, `model`, `firmware`, as given to the runner |
| `controller` | What the driver's `describe()` gave: driver name, transport, firmware build |
| `parameters` | The decoder profile's name, address, empty address and facts, the seed the station and session IDs were drawn from, and the `retry` settings |
| `scenarios` | One entry per scenario run, in order |
| `summary` | Verdicts and invariant findings by feature, NOT_RUN steps by reason, every DYN subindex seen with its count (`dyn_seen`), the steps that were retried (`retried`) and the restores not confirmed (`restore_unconfirmed`) |

Each scenario entry has its `name`, `file`, `standard`, `area`,
`depth`, `status`, `decoder`, `config` and
`notes` as in the scenario file and its folders, the two
station IDs and the session it used (`zid`, `zid2`, `session`) and
its `steps`. A step holds what the scenario asked for (`name`, `id`,
`level`, `cites`, `send`, `expect`), what was done (`sent`, the
packet bytes after substitution, with the CRC), and what came of it:
`verdict`, a
`detail` line, `matched_cutout` (the position in the window of the
cutout that matched, from 1), `captured` (what a capture took, by
`$` name as hex text, such as `{"C8": "91"}`; a `did` capture gives
`{"DID": "091:0A1B2C3D"}`, maker id and unique id; empty for a step
that captured nothing), and every cutout in the window as
`packet`, `ch1`, `ch2` and `framing_error`, and the step's
`invariants`: one entry per finding, with the `cutout` it was in (from
1), the `rule` (a requirement in `coverage.md`), a `detail` line and
`advisory`, true where the check rests on one reading of an open
clause (`scenario-format.md`, "Invariants"); an advisory finding does
not set the exit status.

A step also carries `feature` and `expects_reply`, `always` and
`power_cut_ms` from the scenario, `uncertainty` (null, or the `id`,
`passes` and `misses` of a tentative step, the scenario's `pass` and
`miss`), and `retries`: one entry per retry of a CV read or a
restore write (`scenario-format.md`, "Retries"), with its `retry`
number from 1, the `repeat` copies sent, and its own `sent`,
`verdict`, `detail`, `matched_cutout`, `cutouts` and `invariants`.
In the summary, `not_run` counts the NOT_RUN steps by reason:
`not offered` (the scenario's opening reply never came), `profile` (a
value or fact the profile lacks) and `earlier step`. Each entry of
`retried` names the `scenario`, `step`, `request` and first
`verdict`, the number of `retries`, the copies in each (`repeat`),
and `answered_on_retry`, the retry that passed or null. Each entry of
`restore_unconfirmed` names the `scenario` and `step` of an `always`
step that passed on no attempt. `readings` holds, for each U id, the
tentative steps that ran, each with its `scenario`, `step`, `verdict`
and `consistent_with`, the reading the verdict is consistent with, or
null where a mismatch tells nothing. The run's `layer` (`triage`,
`light`, `full` or `tentative`) is at the top and in the summary;
`harness` is the harness version, and
`interrupted` names the scenario a Ctrl-C ended, when there was one.

Hex is upper case, no XOR byte, and an empty channel is `""`. The
format number rises when a field is added or changed; `format` in
the file says which a reader has.

## vectors.jsonl

One JSON object per line, one line per cutout in any step's window,
whatever the verdict, so that a reply which failed a step is still
kept as a vector of what a real decoder sent. Nothing in a line
comes from the command station: no command strings, no sequence
numbers, only DCC bytes and RailCom bytes, so a vector reads the
same whichever station captured it. The format is a stepping stone:
a later public repository of receiver test vectors will carry the
same bytes in its own format.

| Field | Content |
| ----- | ------- |
| `date`, `decoder` | As in the results |
| `scenario`, `step`, `id` | Where the cutout was seen: the scenario name, the step name and the step's stable id |
| `feature` | The step's feature (`scenario-format.md`, "Features") |
| `request` | The packet the step sent, hex without XOR; for a watching step, the last one sent before it |
| `repeat` | How many times the request was sent back to back |
| `retry` | 0 for the step's own send; from 1 for a retry of a CV read or a restore write |
| `cutout` | Its position in the step's window, from 1 |
| `packet` | The packet on the rails before this cutout, hex without XOR |
| `ch1`, `ch2` | The bytes heard, upper-case hex, `""` for none |
| `framing_error` | Whether the receiver saw a framing error in the cutout |
| `matched` | Whether this is the cutout that passed the step |
| `verdict` | The step's verdict, or the retry's own for a retry line |
| `uncertainty` | Only on a tentative step: the U id its reading belongs to |

`packet` and `request` differ on purpose. A reply may come in the
cutout of a later packet, as a POM value does, so `packet` is what
the decoder had just heard and `request` what it was answering; a
converter needs both to tell a command-related reply from the
datagrams a decoder sends after any packet.
