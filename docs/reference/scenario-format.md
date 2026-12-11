# Scenario Format

A scenario is one JSON file in `scenarios/`, validated against
[`../schema/scenario.schema.json`](../schema/scenario.schema.json)
before anything is sent. It names a behaviour of a decoder, says what
state the decoder must be in for the test to mean anything, and then
lists the steps: each step sends a DCC packet through the station and
says what the decoder's RailCom reply must look like. This document
specifies the fields, the `$` parameters that make a scenario
independent of one decoder's address and identity, the six macros
used in the expected replies, and how a window of cutouts is judged.

## The file

| Field | Meaning |
| ----- | ------- |
| `$schema` | `../../../schema/scenario.schema.json`, so an editor can check the file |
| `name` | Identifier, the same as the file name without `.json`; the loader checks this |
| `description` | What the scenario tests, in a sentence or two |
| `feature` | The decoder feature it tests, for grouping results; see below |
| `depth` | `triage`, `light` or `full`: the lowest run the scenario is in; see "Depth and status" |
| `status` | `firm` or `tentative`: whether the steps give verdicts or record readings; see "Depth and status" |
| `slow` | Optional, default false: the scenario takes more than about a minute on its own; `run_scenarios.py` leaves it out unless `--slow` is given or the scenario is named |
| `decoder` | `vehicle` or `accessory`: which datagram table the macros use |
| `config` | Optional: facts the decoder profile must state; see below |
| `notes` | Required. What the scenario assumes of the decoder and the bench, such as CV28 bits, and what it writes and restores |
| `steps` | The ordered steps; at least one, and the first must send |

`decoder`, `config` and `notes` are recorded in every results file,
but version 1 of the runner does not check them on the decoder; they
say what a reader of the results must be able to assume.

Two things every scenario assumes and so does not state: the decoder
is at the address the runner is given (the profile's `address`) with
RailCom on (CV29 bit 3) and both channels enabled (CV28 bits 0 and
1), and a scenario that sends DCC-A packets
(address 254) starts from a fresh logon, because the runner draws new
station and session IDs for it ("The $ parameters", below).

Some scenarios mean something only if the decoder is set up in a
particular way, and the runner cannot yet read that from the decoder
first. Such a scenario names the facts it needs in `config`, as
`{"cv28_bit4": false}`, and the runner compares them with the decoder
profile in `decoder-railcom.toml` (`../running.md`). If the
profile does not state a fact, or states another value, every step is
`NOT_RUN` with the reason, so a scenario never fails on a decoder it
was not written for.

| Fact | Meaning |
| ---- | ------- |
| `cv28_bit2` | CV28 bit 2: dynamic channel 1 use (RCN-217 5.2.1) |
| `cv28_bit3` | CV28 bit 3: ID 3 (Info1) in channel 1 (RCN-217 5.2.2) |
| `cv28_bit4` | CV28 bit 4: logon at long address 0 (RCN-217 5.2.4) |

## Folders

The scenarios live in one folder per standard, and under it one
folder per functional area: `scenarios/rcn-217/pom/`,
`scenarios/rcn-218/logon/`, `scenarios/rcn-225/cv-page/`. A scenario
is under the standard whose requirement it tests, so a reader who
starts from a clause of RCN-218 looks in `rcn-218/`; a scenario that
cites only the packet standards RCN-211 to RCN-214 is under
`rcn-217/`, because the reply it checks is a RailCom reply. The
folders are listed in the loader (`AREAS` in `scenario.py`) and in
`../scenarios.md`; a file anywhere else does not load.
`docs/reference/clause-index.md`, generated from the files, lists every clause
cited with its scenarios; `docs/reference/catalogue.md`, also generated, shows
every scenario as a table of its steps.

| Standard | Areas |
| -------- | ----- |
| `rcn-217/` | `silence`, `channel-1`, `channel-2`, `pom`, `xpom`, `dyn`, `cv-auto`, `location`, `accessory` |
| `rcn-218/` | `logon`, `assign`, `select`, `state`, `session` |
| `rcn-225/` | `cv-page`, `identity` |

## Depth and status

A run need not be the whole set. Two fields of the file say how much
of a run a scenario is in. `depth` is the lowest of three layers the
scenario belongs to, and `status` says whether its steps give
verdicts. `decoder-railcom --layer NAME scenarios/` runs the scenarios of
that layer and the layers below it; the default is `full`. The layers
nest, so a decoder that passes `light` has passed `triage` on the way.
One exception: `dyn-variables-lite` is replaced in `full` by
`dyn-variables` (below).

Three scenarios take well over a minute each on a station that sends
about fifty packets a second: `dyn-variables` (about ten minutes at
5,000 cutouts per live value), `reply-soak` and
`dcca-address-sweep`. They carry `"slow": true`, and the quick start
leaves them out unless `--slow` is given or the scenario is named,
so that a first run takes a few minutes. Marking a scenario slow
does not change its depth or its verdicts.

| Layer | Question it answers | What is in it |
| ----- | ------------------- | ------------- |
| `triage` | Does the decoder talk, which features does it have, does it break any rule of the protocol | One or two scenarios per feature that write no CV, `instruction-coverage`, and `dyn-variables-lite`, which watches 1,000 cutouts per live value; about 75 steps |
| `light` | Does each clause hold, tested once | Everything else that tests one command or rule once, including the benign CV writes with their restores and the DCC-A negative cases |
| `full` | Everything the standard settles | The exhaustive scenarios (the 127-address sweep, the 20-station series, `dyn-variables` at 5,000 cutouts) and `pom-readonly-write` |
| `tentative` | Which reading of each unclear clause does the decoder follow | The scenarios with `status` tentative only ("Tentative scenarios" below); nothing in them is a verdict, so the default run stops below them |

The first three layers are the three values of `depth`, and they give
verdicts; the fourth is the `status` tentative, which gives readings.
The loader keeps them apart: a step with an `uncertainty` loads only
in a scenario with `status` tentative, and a tentative scenario must
hold at least one such step, so a firm scenario has only tests
with a defined answer. A
`--layer tentative` run is the whole set, verdicts and readings, in
one results file.

The invariant checker runs on every cutout at every layer, so a
triage run catches a decoder that sends a bad code, a reserved
identifier or a datagram out of order even though it checks few
clauses. Below `full` the live-value windows are short, so the
feature row ("Features" below) says `tbd` rather than `no` for a DYN
variable not seen, and the results file records the run's `layer`.
`dyn-variables-lite` is the one scenario that is not in a full run,
where its 5,000-cutout sibling takes its place. `--check` validates
every file given whatever the layer.

## Features

Every scenario names the feature it tests in `feature`, and a step
may name another where it tests something else, such as a POM read
inside a DCC-A scenario. Results are counted by feature, and the
summary of a run lists the verdicts under each feature.

The keys below are the list of decoder features. A summary can also
give a feature row: one yes, no or tbd for each key marked "row".
The other keys are counted but have no place in the row; `silence`
is one of them, because every decoder that follows the standard
passes it, so it does not tell decoders apart.

| Group | Key | Feature | Feature row |
| ----- | --- | ------- | ----------- |
| Presence | `ch1` | Address in channel 1 | row |
| Presence | `ch2` | Channel 2 answered for every addressed packet | no |
| Presence | `silence` | No reply where none is due | no |
| CV access | `pom` | POM: CV read, write, bit write and verify | row |
| CV access | `xpom` | XPOM | row |
| CV access | `block` | The RailCom block, CV31 = 0 and CV32 = 255 | no |
| Live values | `speed`, `load`, `temp`, `volts`, `fuel`, `stats`, `dir` | The DYN variable for each | row, one each |
| Live values | `dyn` | DYN datagrams, any variable | no |
| Logon | `dcca` | DCC-A, RCN-218 | row |
| Logon | `cvauto` | XF3, CV-Auto | no |
| Logon | `location` | XF1, the location request | no |
| Logon | `search` | Track search after a power cut | row |
| Options | `hicur` | High-current RailCom | row, no scenario yet |
| Accessories | `accessory` | Accessory decoders | no |

POM writes share the `pom` key with reads. RailComPlus is
proprietary and in no RCN, so it is not a feature here.

The value in the row is yes when a step of that feature which
expected a reply passed, no when its steps ran and drew only no reply,
a deviation or `ABSENT`, and tbd when none ran or the only answers failed,
since a wrong answer still shows the feature is there. A live value
is also yes when its DYN variable came in any cutout of the run after
a packet to the decoder's address, whatever step was watching then;
the summary lists every DYN subindex seen, by its RCN-217 Table 13
name, with counts. A pass on a silence check counts for nothing, as
a decoder without the feature
passes it too. A run does not print or record the row.
`decoder-railcom --summary runs/<run>/results.json --website-row`
works it out from the recorded steps; below `full` it says `tbd`
rather than `no` for the live values. The row is a suggestion for a
person to check (`../running.md` says what the author uses it for).

## Steps

A step has an `id`, a `name`, an optional `send`, an `expect`, a
`cutout_window`, a list of `cites` and a `level`, with an optional
`capture`, `always`, `cutouts_after`, `power_cut_ms`, `uncertainty`,
`needs`, `unless`, `note` and `feature`. A step's `feature` names a feature
other than the scenario's, for a step inside a DCC-A scenario that
tests POM, for example ("Features", below).

The `id` is the step's stable key, for results and reports: the
scenario name, a hyphen and a number of two or three digits, as in
`pom-read-03`. The loader checks that the prefix is the scenario
name and that no id repeats in the file. A number is never reused:
a new step takes the next free number, whatever its place in the
file, and a deleted step's number stays retired. Steps still run in
file order. The `name` is for a reader; it may repeat in a file.

`send` is the DCC packet to put on the rails, as `{"packet": "03 E4
07 00", "repeat": 1}`: the address and data bytes in hex, without the
XOR check byte, which the driver or the station adds, and how
many times to send it (default 1, at most 15). The harness puts one
idle packet between two copies, except between DCC-A packets (address
254), which go back to back; "How a window is judged" below gives
the clauses. A hex
digit written before a `$` name, as in `D$MH`, makes one byte from
that digit and the name's nibble. Nothing in a scenario
names a command station; the driver turns the bytes into whatever
its station takes (`controllers.md`). A DCC-A packet of eight bytes
or more carries an RCN-218 CRC, which the scenario asks for with
`$CRC` as its last byte; for six and seven bytes the standard is
unclear (`coverage.md`, U-07), and no scenario puts a CRC there. A
step without `send` sends nothing and watches the cutouts that follow
the previous step's matching cutout, which is how a reply that may
come late, or a pattern over successive cutouts, is written.

`cutout_window` is how many cutouts the step reads (at most 5,000):
the ones a reply may arrive in, or, with `match: all` ("Expected
replies" below), the ones that must all fit,
counted from the sent packet's own cutout, which is the first: a
direct reply such as ID15 to LOGON_ENABLE comes there. The runner
reads the controller's cutout stream forward from before the send
until it sees the packet it sent, which allows for a station that
queues the packet behind its own traffic; if the packet never
appears within 3 s the step is an `ERROR`. For a step that does not
send the count starts at the cutout after the previous step's match.
Only cutouts after packets to the same address count. The address is
the first packet byte (254 for DCC-A, 128 to 191 for an accessory)
or the 14-bit long address for 192 to 231.

Most steps send one or two copies and ask for a window of ten or
more, so the window fills only if more packets go to the address.
The harness sends them, and it sends them by one rule on every
station: after the step's own packets, one speed packet to the
step's address for each cutout the window still lacks, each with an
idle packet before it, and nothing more. Between steps the station
sends idle packets only. The rule, with its table, is under "How a
window is judged" below; another harness must follow it to give the
same verdicts.

`cites` names each clause the step checks, as `document` (standard
and edition, `RCN-218 2026-07-27`), `clause` and `item`, the latter a
few words on what the clause requires. The editions are the German
originals from <https://normen.railcommunity.de/>. The editions cited
are RCN-211 2026-07-27, RCN-212 2025-11-24, RCN-213 2023-09-01,
RCN-214 2025-11-24, RCN-217 2025-11-24, RCN-218 2026-07-27 and
RCN-225 2026-07-27. The text here paraphrases them in English; the
German clause is the authority.

`level` is `mandatory` where the clause is unambiguous, so that a
mismatch is a `FAIL`, or `advisory` where the standard allows other
replies or can be read more than one way, so that a mismatch is a
`DEVIATION`, or `optional` where the standard leaves the feature to
the decoder, such as XPOM or which DYN variables it sends, so that a
mismatch is `ABSENT`: the option was not taken, which is no fault.
The `note` says why a step is advisory or optional when that is not
obvious from the citation.

`capture: "did"` takes the 12-bit maker code and 32-bit unique ID
from the step's matching ID15 reply (RCN-218 4.1), so that later
steps can address the decoder with `$MH`, `$ML` and `$UID`. If the
step does not pass, the rest of the scenario is not run.

`capture: "cv:NAME"` takes the value of the first ID 0 (POM) datagram
in the matching cutout's channel 2 as `$NAME`, two hex digits, for
later steps' packets and patterns. It is how a scenario that writes a
CV first learns the value to put back. If the step does not pass or
holds no ID 0, the rest of the scenario is not run, so nothing is
written whose original is unknown. A second capture under the same
name must give the same value, or the scenario stops there: a POM
value may come late, in the window of the next read, and a scenario
that is to write a CV back reads its original twice for that reason.

Two more kinds take other values the same way, and stop the scenario
the same way when the reply holds none; each name may be captured
once. `capture: "xpom:NAME"` takes the four CV bytes of the first
XPOM reply (ID 8 to 11, RCN-217 5.6) as `$NAME`, four bytes with
spaces for a packet, and as `$NAME0` to `$NAME3`, one byte each for a
pattern such as `{SYM:8,$NAME0}`. `capture: "state:NAME"` takes the
changeflags and the 12-bit changecount of an ID13 reply (RCN-218 4.2)
as `$NAMEF`, two hex digits, and `$NAMEC`, three.

A capture on an `optional` step is the exception: a value the decoder
need not have does not stop the scenario. The step is `ABSENT` or
`NO_REPLY` as usual, its name has no value, and a later step that
uses the name is `NOT_RUN` ("$NAME has no value in this run"), and
so is every step after it except the `always` steps. Because of that,
an `always` step may not use a name captured on an optional step:
the write it puts back would have gone ahead and the restore would
not run; the loader refuses such a file. The identify scenario
(`rcn-225/identity/`) is the model: only its CV8 read is mandatory.
What every capture took is in the results as `captured`
(`output-formats.md`).

`expect.compare` checks a value decoded from the cutout, beside the
patterns: `{"what": "changecount", "op": "gt", "value": "$C1C"}`
passes only on a cutout whose patterns fit and whose changecount is
above the one captured as `$C1C`. `what` is `pom` (the ID 0 value in
channel 2), `xpom0` (the first byte of an XPOM reply), `changeflags`
or `changecount` (from an ID13); `op` is `eq`, `ne`, `gt` or `lt` on
the number, or `bits_set` and `bits_clear`, which pass when every bit
set in `value` is set, or clear, in the decoded value; `value` is two
hex digits (three for `changecount`) or a `$` name. A cutout with no
such value does not fit. Equality of a POM value needs no `compare`:
`{SYM:0,$V}` already does it, and `{SYM:0,!$V}` the opposite.

`cutouts_after` is `address` by default: the window holds the
cutouts after packets to the address the step sent to.
`cutouts_after: "vehicle"` fills the window with the cutouts after
packets to any vehicle address instead. A decoder alternates ADR1 and ADR2
over every vehicle packet (RCN-217 5.2), including the station's
packets to other locos, so a check of the alternation must see them
all.

`power_cut_ms` takes the track power off for that many milliseconds
before the step's `send`, for what a decoder does only after a power
break. The driver does it (`controllers.md`), so the scenario still
names no command station. A step with it must have a `send`. The
runner then waits `power_up_s` seconds from the decoder profile
(default 3) before the `send`, because a decoder needs time to start:
one decoder sent nothing at all for 2.2 s after the power came back,
and a station that sends at once would otherwise judge it while it
was still starting.

`needs` names an earlier step of the same scenario; the step is
`NOT_RUN` (reason `needs`) unless that one passed. It is for a step
that would pass trivially otherwise: a watch for "no CV-Auto datagram
after XF3 off" says nothing on a decoder that never sent one, so it
needs the step that saw the stream.

`unless` is the mirror of `needs`: it names an earlier step of the
same scenario, and the step is `NOT_RUN` (reason `unless`) when that
one passed. It is for a step that only has work to do when an
earlier check did not pass. The step's own verdict decides, not a
pass on a retry, so a check that needed a retry leaves the step to
run. A step may carry both `needs` and `unless`.

`always: true` marks a step that runs even after an earlier step
stopped the scenario, with an `ERROR` or a failed capture: it is for
putting back what the scenario changed. An always step that needs a
value the scenario never captured is itself `NOT_RUN`, and no step
runs on a decoder whose profile does not meet `config`. A scenario
that writes a CV reads it first with a capture and ends with always
steps that write the original back. Some scenarios then read the CV
again.

A restore may be preceded by an always step that reads the CV and
expects the original value, with the restore write `unless` that
read. A CV the scenario never changed is then not written: on a
decoder whose page pointer is fixed (RCN-225 2.1), the pointer
writes are refused, the pointer still holds its original value, and
no write is sent to put it back. In every other case, another value,
ACK then NACK or no reply, the read does not pass and the write is
sent, so a doubt always ends in a write.

That read is the second of two reads of the same CV. A POM value
may come late, in the window of the next read, which is why a
capture is read twice. A single read after a read of another CV
could show that other CV's value, and where that value equals the
original the write would be left out wrongly. The first read is
therefore sent only to take in a late value: its pattern is
`{DG}*`, which any reply matches, so it is not judged. The read
after it can then only show the CV itself, late or not.

## The $ parameters

A `$` name in `send` or in an `expect` pattern is replaced before the
step is run. All values are upper-case hex bytes separated by spaces,
except `$MH`, which is one hex digit.

| Name | Value |
| ---- | ----- |
| `$A` | The run's vehicle address as packet bytes: one byte, or two for a long address |
| `$AL` | The run's address written in the 14-bit form, two bytes; for a short address that names a different decoder (RCN-225, CV29 bit 5) |
| `$ADR1`, `$ADR2` | The data byte of the ADR1 and ADR2 datagrams for it (RCN-217 Table 11) |
| `$AT` | Its two LOGON_ASSIGN address bytes, temporary (RCN-218 3.6, Annex D) |
| `$AT00`, `$AT01` | The same address with the reserved modes BB = 00 and 01 |
| `$E` | The profile's `empty_address`, a vehicle address no decoder uses, as packet bytes |
| `$SPD` | The speed instruction every speed packet uses, from the profile's `speed`: by default `3F 95`, 128 steps forward at speed 20; `3F 80` stops |
| `$BRD`, `$BWR`, `$BBIT` | The two POM instruction bytes to read, write and bit-write the profile's `benign_cv` (RCN-214 2); the data byte follows |
| `$BX` | The three XPOM address bytes of `benign_cv` (RCN-214 4): CV31, CV32, then the CV number less 1; the instruction byte `E4`, `EC` or `E8` goes before it |
| `$XRD` | The two POM instruction bytes to read the profile's `missing_cv`, a CV the decoder does not have |
| `$L`, `$LADR1`, `$LADR2`, `$LAT` | The profile's `long_address`, a free long address: as packet bytes, its ADR1 and ADR2 data bytes and its temporary LOGON_ASSIGN bytes |
| `$LAT00`, `$LAT01` | The long address with the reserved modes BB = 00 and 01, as `$AT00` and `$AT01` for the run address |
| `$WISH` | The first two bytes of a ShortInfo whose wish address is the run address (RCN-218 5.1, Annex D): the format bit, A13..A8 and A7..A0; `{BITS:0,16,$WISH}` matches such a ShortInfo in `bundled` |
| `$UIDX` | The unique ID with every bit inverted: another decoder's ID, for a SELECT or LOGON_ASSIGN that is not for this decoder |
| `$ZID`, `$ZID2` | Two station IDs, two bytes each; defaults `12 34` and `43 21` |
| `$S`, `$S1` .. `$S7` | The scenario's session ID and the seven above it |
| `$MH` | The maker code's top four bits, one hex digit, as in `D$MH`; from a `capture: "did"`, the profile's `did` or `--did` |
| `$ML` | The maker code's low byte; same source |
| `$UID` | The four bytes of the unique ID; same source |
| `$CRC` | In `send` only, as the last byte: the RCN-218 CRC-8 of the bytes before it |
| `$CRCX` | As `$CRC`, with every bit inverted: a CRC that is certainly wrong |

A `$` name whose value comes from the decoder profile, such as `$E` or `$L`,
leaves its step and the rest of the scenario `NOT_RUN` when the
profile does not give it, with the reason in the results.

The runner draws two new station IDs and a new session ID for
every scenario, so that its first LOGON_ENABLE comes from a station
the decoder has not seen with a session changed by more than 1,
either of which RCN-218 7.1 says forces a fresh logon whatever the
decoder stored. A scenario can therefore start from any stored
session. Both are changed because on the bench a new station ID
alone did not always force a new logon. The values come from a
generator seeded per run, printed and recorded, so `--seed` repeats a
run exactly.

## Expected replies

`expect` holds `ch1` and `ch2`, each a Python regular expression over
the upper-case hex string of the bytes the station recorded on that
channel, an optional `bundled`, and an optional `match`. The pattern
must match the whole string. `bundled` is matched over the bytes of
both channels as one string, channel 1 first; it is for a DCC-A reply,
which uses the two channels as one 48-bit message (RCN-218 4), so that
"eight ACKs or eight NACKs" is `{ACK}{8}|{NACK}{8}` and a mixture of
the two, or ACKs in one channel and NACKs in the other, does not
pass. An empty pattern means silence on that channel; a channel
left out may hold anything. One pattern per channel per step; any
alternatives are written in the regex itself, as in
`{SYM:1,$ADR1}|{SYM:2,$ADR2}`.

A reply that may share its channel with other datagrams must be
matched datagram by datagram, never with a byte-aligned wildcard such
as `(?:..)*`. Datagrams are two, three or six symbols long, so a
wildcard lets a pattern start inside another datagram: in the DYN
datagram `59A5D2` the last two bytes read as an ID 0 POM reply, and
that falsely passed a POM step on the first bench run. `{DG}` is the
right wildcard: a POM value anywhere in the channel is
`{DG}*{SYM:0,*}{DG}*`, and an XPOM reply `{DG}*{SYM:8,*}{CODE}{4}{DG}*`.

### Macros

Seven macros, expanded from the 64-entry 4/8 code table of RCN-217
before matching. Each expands to one non-capturing group, so a regex
quantifier after it repeats the whole macro: `{NACK}{6}` is six
NACKs.

| Macro | Matches |
| ----- | ------- |
| `{CODE}` | Any one of the 64 data code bytes |
| `{ACK}` | `0F` or `F0` (RCN-217 Table 2) |
| `{NACK}` | `3C` |
| `{SYM:id,data}` | The two code bytes of a 12-bit datagram: 4-bit `id` (decimal) and 8-bit `data` (two hex digits, `*` for any, or `!XX` for any but `XX`; a `$` name is substituted first) |
| `{DYN:sub}` | The three code bytes of a DYN datagram (RCN-217 5.5): ID 7, any 8-bit value, then subindex `sub` (decimal, or `*` for any) |
| `{DG}` | Any one whole channel 2 datagram, or an ACK or NACK code: each identifier of RCN-217 Table 6 (vehicle) or Table 7 (accessory, by the scenario's `decoder`) followed by the code bytes its length needs |
| `{BITS:offset,width,value}` | For `bundled` only: a whole 48-bit DCC-A reply (RCN-218 4) with one bit field fixed, bit 0 at the top; `value` is hex, as many digits as the width needs, spaces allowed, a `$` name substituted first; several fields are separated by `;`, as in `{BITS:0,16,$WISH;42,1,0}` |

`{SYM:id,data}` serves every reply whose first 12 bits are a 4-bit
identifier and 8 bits: the channel 1 address halves, a POM reply, the
head of an XPOM reply (`{SYM:8,*}{CODE}{4}`), and in DCC-A the
channel 1 part of a bundled reply, where the 4-bit ID is followed by
EXT1 and EXT2 (`{SYM:15,*}` for ID15). `{DYN:*}` takes any
subindex, because a decoder chooses which variables it sends.

### How a window is judged

The runner reads up to `cutout_window` cutouts and gives the step
one verdict.

| Verdict | When |
| ------- | ---- |
| `PASS` | `match: any` (the default): one cutout matched both patterns. `match: all`: every cutout did |
| `FAIL` | A mandatory step did not match, and the decoder sent something |
| `DEVIATION` | The same for an advisory step |
| `ABSENT` | The same for an optional step: the decoder does not offer the feature |
| `NO_REPLY` | Bytes were expected and every cutout was silent, or no cutout was seen at all |
| `ERROR` | The controller refused the packet, or the station reported no cutout for it; the scenario stops |
| `NOT_RUN` | An earlier step this one depends on failed, an earlier check named in `unless` passed, or the decoder profile lacks a value or fact the scenario needs |

The window is filled by one rule, the same on every station,
because a decoder answers in the cutouts of the packets it is sent,
and another harness must send the same packets to give the same
verdicts. A decoder may answer a CV read in the cutout after the
next packet to its address (RCN-217 5.1.1), so a window needs
packets to the address after the step's own. The harness sends
them; the station sends nothing to a vehicle address of its own
accord.

| Situation | What goes on the track |
| --------- | ---------------------- |
| Nothing to send | Idle packets, from the station |
| A step's own packets | As the step says |
| Window no larger than the copies sent | Nothing more |
| Window larger than the copies sent | Idle, speed, idle, speed, up to the count |
| Step without `send` | Idle, speed, for what the window lacks |
| CV read or write with no match yet | Batches of four idle and speed pairs |
| Step to an address that is not a vehicle's | Nothing more |

The speed packet is the address bytes of the packet the step sent,
followed by the bytes of `$SPD` from the decoder profile. For a step
without `send` the address is that of the last packet the scenario
sent. An address that is not a vehicle's is never fed: DCC-A at 254,
an accessory, broadcast and the idle packet. A DCC-A step whose
window is larger than its copies therefore gets only the cutouts of
its own copies.

The count is fixed when the step starts. For a step with `send`
it is the window less the copies sent. For a step without `send` it
is the window less the cutouts after packets to the address (or to
any vehicle, with `cutouts_after: "vehicle"`) that were read and not
used by the step before, less the speed packets sent whose cutouts
have not yet come in. The harness keeps at most four speed packets
ahead of the cutouts it has read. The idle packet before each speed
packet keeps two packets to the decoder from going out back to back:
RCN-211 section 6 requires a decoder to handle packets to its
address only when they are at least 5 ms apart, and RCN-211 4.2
names the idle packet as the way to make that gap. The copies of one
step get an idle packet between them for the same reason. A CV write
still counts as sent twice: RCN-214 2.4 says that the two packets
need not follow each other directly on the track, and that only
another packet to the same decoder between them cancels the write.
An idle packet is not a packet to the decoder. For an XPOM write
this is a reading of RCN-214 4 (U-40 in `coverage.md`). DCC-A packets (address
254) are the exception and go back to back, because RCN-218 1.2 says
that no minimum gap applies between its messages. The one exception to
the fixed count is the reply-time rule below. The cutouts of the
speed packets count in the window like any other, and they are in
the results and the vectors.

A silence check is written with both patterns empty and `match: all`,
so that one silent cutout among several does not hide a reply in the
other. `NO_REPLY` is kept apart from `FAIL` because it says nothing
about what the decoder would have sent, only that the station heard
nothing; on a track without the decoder the scenario cannot fail.

### Reply time

RCN-217 5.1.1 and 5.1.2 give a decoder 0.5 s to answer a CV read or
write, and have the station address the decoder regularly so that it
can answer. A count of cutouts is not a time, so the runner applies
one rule to every step that sent a POM or XPOM read or write
(instruction `1110-01xx`, `1110-10xx` or `1110-11xx` after a loco
address) and passes on any one matching cutout:

- If the `cutout_window` holds no match, the runner reads on until
  0.5 s have passed since it saw the sent packet's cutout, and judges
  every cutout read. A match in a later cutout passes the step.
- While it reads on, the runner keeps the decoder addressed, so that
  it has cutouts to answer in: each time no speed packet is owed and
  none is in flight, it sends four more pairs of an idle packet and
  the step's speed packet. The reading ends at the first match. Up
  to three of these packets may then still be on their way; the
  runner waits for their cutouts before the step ends, so that the
  next step starts with none outstanding. These packets and their
  cutouts are in the vectors like any others.

The rule follows from what the step sent. It does not apply to a
`match: all` step, so a silence check is not lengthened, nor to a
step with an `uncertainty`, whose window is part of the reading it
records. It never shortens a window. The time is the host's, taken when the
runner reads the cutout, so it is at least the 0.5 s of the track.
Another harness must do the same to give the same verdicts.

### Retries

Scenarios send a CV read once, as RCN-214 describes a read, and the
step's verdict always comes from that single send. Some decoders
answer a read only when it is repeated, though: one decoder answered
a POM read of some CVs only when the packet came as three
copies. Without its value, a scenario that captures a CV
before writing it stops, and every later step goes unrun.

So the runner, not the scenario, applies one rule: a step that sent a
POM or XPOM read (instruction `1110-01xx` after a loco address),
expected a reply, and did not pass is sent again as `repeat`
copies, up to `max_retries` times, stopping at the
first that passes. Both numbers come from the `[retry]` table of
`decoder-railcom.toml`; the defaults are one retry of three copies, and
`max_retries = 0` turns retries off. The rule follows from what the
step sent and expected, so it covers every read, including one that
expects a NACK, but not a silence check or any other packet.

Writes are retried only in an `always` step, the restore that puts a
CV back: a POM or XPOM write (`1110-10xx` or `1110-11xx`) there that
did not pass is retried in the same way, since one decoder took a
restore write only as three copies. A write in any other step is
what the step tests, so it keeps its single attempt.

A retry is recorded beside the step, never in place of it. The step
keeps its own verdict, so a decoder that needs the repeat still shows
the failure. Each retry has its own verdict, cutouts and invariant
findings in the results, and its vector lines carry `retry` from 1
and the copies sent in `repeat`. A value captured from a retry is the
decoder's own value, so it may be written back later, and its detail
line says which retry it came from. The run summary lists every
retried step under `retried`: the request, the first verdict, and
the retry that passed, if any. For the feature row, a
reply that passed only on a retry counts as the decoder offering the
feature, since it did answer; the `retried` list is there so that
the person checking the row sees which answers needed it.

If an `always` step still has not passed after its retries, the
runner prints a warning at once, and the summary lists the step under
`restore_unconfirmed` and repeats the warning: the decoder may be
left with the value the scenario wrote, and must be checked by hand
before the next run. A check read that another step names in
`unless` is not a restore and raises no warning: when it does not
pass, the restore write after it is sent and is judged instead. A
restore that is `NOT_RUN` raises no warning either.

A retry can draw a late reply into the next step's window, as any
read can. The confirming second read before a write (`capture`,
under "Steps") guards the writes against that.

### Invariants

Apart from its verdict, every cutout in a step's window is checked
against the rules any reply must keep, whatever the step was for:
valid 4/8 codes and no reserved code, at most 2 bytes in channel 1
and 6 in channel 2, one datagram of an identifier from RCN-217 Table
5 and never ACK or NACK in channel 1 after a vehicle packet, whole
datagrams of Table 6 or 7 in channel 2 and nothing but ACK or NACK
after a leading one, the identifier order of RCN-217 3.1 after a
vehicle packet, and both channels or neither after a DCC-A packet.
After a vehicle packet two rules of meaning are checked too: the
identifiers RCN-217 Table 6 ties to a command appear only after it,
which is ID 1, 2 and 14 never (their command is to the broadcast
address) and ID 3 only after an XF1 off, with ID 0 and 8 to 11 left
out under U-05; and a DYN subindex is one Table 13 assigns, not a
reserved one.
A ShortInfo or ID13 reply to a SELECT or LOGON_ASSIGN is also checked
for its CRC, over bytes 0 to 4 with start value 0, and for its
reserved bits: ShortInfo byte 0 bit 6 and byte 3 bit 0, ID13
changeflag F6 and capability bit 21. The two are told apart by the
command sent: a SELECT draws ShortInfo, a LOGON_ASSIGN draws ID13.
Each finding names its requirement in `coverage.md`. Findings are
listed with the step in the results and printed as they are found.
A finding makes the run's exit status 1, the same as a `FAIL`, with
two exceptions. The ID13 CRC check rests on one reading of RCN-218
4.2, which does not state the CRC's coverage or start value (U-12).
The ShortInfo byte 0 bit 6 check conflicts with Annex D, which sets
the top bits of the high address byte (U-11). Those two findings are
marked `advisory` in the results. The runner prints an advisory
finding as "advisory invariant" when it is found, counts it
separately in the run's last line, and never counts it towards the
exit status.

### Tentative scenarios

Where the standard can be read two ways (`coverage.md`, "Points where
the standard is unclear"), a step can say which reading a decoder's
reply is consistent with, instead of judging it. Such a step carries
an `uncertainty` with the U id, a `pass` reading, which a PASS is
consistent with, and where the two readings are the only outcomes of
the send, a `miss` reading, which a mismatch is consistent with:

```json
"uncertainty": {
  "id": "U-20",
  "pass": "B: a wrap from 0xFF to 0x00 is a new session, the decoder logs on",
  "miss": "A: the wrap is a rise of 1, the decoder stays silent"
}
```

Where more than two readings are possible, or one send would change
the decoder's state, each reading gets its own step with a `pass`
only, so that a PASS on one of them names the reading. The step must
be `advisory` or `optional`: no reading is a fault, so no tentative
step can fail a run. The run summary lists the readings observed by
U id as "consistent with" a reading, and the results file keeps them
under `readings`; the vectors file marks each cutout of such a step
with its U id. Every such step is in a scenario
with `status` tentative, the `tentative` layer ("Depth and status"
above); the other steps of those scenarios are the set-up (a logon,
a CV read) and the restores. What a decoder does settles nothing: the
readings are evidence for a clarification request to the
RailCommunity, not a ruling.
