# Output Formats

Each run writes a folder `runs/<date>-<time>-<maker>-<model>/` with
four files: `log.txt`, every step and cutout as the console would
show them; `vectors.jsonl`, which keeps every cutout the run saw as a
request/reply pair and holds nothing that depends on the command
station used; `results.json`, the full record of the run with
its verdicts and the controller that ran it; and `wire.log`, every
line that went to and came from the command station (see "wire.log"
below). `runs/latest.txt` names
the newest run folder. `runs/` is git-ignored;
results name a real decoder and are not committed.

## results.json

One JSON object, `"format": "decoder-railcom-scenarios/14"`.

| Field | Content |
| ----- | ------- |
| `date` | Start of the run, ISO 8601 with the offset |
| `decoder` | `maker`, `model`, `firmware`, as given to the runner |
| `controller` | What the driver's `describe()` gave: driver name, transport, firmware build |
| `parameters` | The decoder profile's name, address, empty address, facts and `power_up_s`, the seed the station and session IDs were drawn from, and the `retry` settings |
| `scenarios` | One entry per scenario run, in order |
| `summary` | Verdicts and invariant findings by feature, NOT_RUN steps by reason, every DYN subindex seen with its count (`dyn_seen`), the steps that were retried (`retried`), the restores not confirmed (`restore_unconfirmed`) and the cutout records the station lost (`lost_records`) |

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

A step also carries `feature` and `expects_reply`, `always`,
`unless` (null, or the name of the check step) and `power_cut_ms`
from the scenario, `uncertainty` (null, or the `id`,
`passes` and `misses` of a tentative step, the scenario's `pass` and
`miss`), and `retries`: one entry per retry of a CV read or a
restore write (`scenario-format.md`, "Retries"), with its `retry`
number from 1, the `repeat` copies sent, and its own `sent`,
`verdict`, `detail`, `matched_cutout`, `cutouts` and `invariants`.
In the summary, `not_run` counts the NOT_RUN steps by reason:
`not offered` (the scenario's opening reply never came), `profile` (a
value or fact the profile lacks), `needs` (the step it builds on did
not pass), `unless` (the check it names passed, so it had nothing to
do) and `earlier step`. Each entry of
`retried` names the `scenario`, `step`, `request` and first
`verdict`, the number of `retries`, the copies in each (`repeat`),
and `answered_on_retry`, the retry that passed or null. Each entry of
`restore_unconfirmed` names the `scenario` and `step` of an `always`
step that passed on no attempt, other than a check step that another
step names in `unless`. `readings` holds, for each U id, the
tentative steps that ran, each with its `scenario`, `step`, `verdict`
and `consistent_with`, the reading the verdict is consistent with, or
null where a mismatch tells nothing. The run's `layer` (`triage`,
`light`, `full` or `tentative`) is at the top and in the summary;
`harness` is the harness version,
`interrupted` names the scenario a Ctrl-C ended, when there was one,
and `stopped` names the scenario in which the link to the station
failed and says why; the steps of that scenario are not kept.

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

## wire.log

`wire.log` holds every line that crossed the link to the command
station, in both directions, written before the driver parses it. A
run made on a station that is not to hand can therefore be diagnosed
from its run folder: a fault in the station shows as a line that is
wrong or missing, a fault in the driver or the runner as a wrong
reading of a line that is right. The `test-station` driver writes
it; the `zimo-klug` driver does not, so a KLUG run's wire log holds
only the notes.

Each entry is one line, `<us> <dir> <text>`. `us` is the time in
microseconds since the log was opened, on the host's clock. `dir` is
`>` for a line to the station, `<` for a line from it and `#` for a
note. `text` is the line without its line end; a byte outside
printable ASCII is written `\xNN` and a backslash `\\`, so every
entry gives back the exact bytes. The notes give the harness version,
the controller, the run's settings (`settings`, one JSON line: the
decoder profile, the retry settings, the seed and the scenarios in
order), the start of each step, every clock reading the runner took
(`clock`, in microseconds on the log's scale) and what every `mark`
and `cutouts` call of the `test-station` driver returned, empty ones
included, every error, and every line of `log.txt`, so the station's
lines can be read beside the steps.

```text
          12 # step pom-read pom-read-01
        1530 > SEND 4 1 03E40000E7
        1712 < OK SEND 4
        6230 < C 4711 4 03E40000E7 - - .
       11104 < C 4712 - 033F95A9 99A5 ACA5 .
```

A `test-station` wire log can be played back exactly:
`run_scenarios.py --station replay:<run>/wire.log`, or
`decoder-railcom --controller test-station --host
replay:<run>/wire.log`, runs the recorded scenarios with the recorded
settings and seed, read from the `settings` note, against the
recording instead of a station. The replay runs on the recording's
clock: each clock reading returns the recorded reading, each `mark`
and `cutouts` call returns exactly what the recorded call did, and
each station line becomes readable at the time it was recorded. The
runner therefore takes every decision on the same facts as in the
recording and sends the same lines, so a fault in the driver or the
runner can be reproduced from a run folder alone. A replay of a full
bench run gave the same results, summary and vectors as the run.
Each line the driver sends must be the next host line in the
recording; the first that differs, or a call the recording did not
make, stops the run with both sides in the error, which shows where
the driver now does something else. A log written before the
`settings` note was added needs the run's decoder settings and
`--seed` given, and is played back on its lines alone, which can part
from the recording where the runner's own computing time decided
something. A log recorded before draft 0.9 of the test-station
protocol does not replay with this driver, because its `SEND` and
`IDLE` lines lack the XOR byte. Such a log replays with the commit
that recorded it, or with the git tag `test-station-protocol-0.8`.
In the same way, a log recorded before the runner sent the speed
packets that fill a window does not replay now: that runner set a
speed packet as the station's background, and the runner now sends
`IDLE -` and the speed packets itself, so its lines differ from the
first step on. A replay that parts from its recording is how a
change in the runner shows; such a log replays with the commit that
recorded it.

A `test-station` wire log holds about two lines for every cutout,
the record and its share of the notes: a default quick start on the
bench wrote 33,190 lines for 17,235 cutouts, 1.5 MB.
