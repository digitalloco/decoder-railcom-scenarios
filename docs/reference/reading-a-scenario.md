# Reading a Scenario

The words this repository uses, one step followed from the file to
the bytes on the rails, and the notation of a scenario file. The full
format is in `scenario-format.md`.

## Words used here

| Word | Meaning in this repository |
| ---- | -------------------------- |
| Cutout | The gap the command station leaves after each DCC packet, in which the decoder transmits (RCN-217 2) |
| Channel 1, channel 2 | The two parts of the cutout: 2 bytes, then 6 bytes |
| Datagram | One RailCom message: a 4-bit identifier (ID) and its data, sent as 4/8-coded bytes |
| POM, XPOM | Programming on the main: a CV read or write to a running decoder (RCN-214); XPOM reads four CVs at once |
| DCC-A | Automatic logon: the station finds decoders at address 254 and assigns addresses (RCN-218) |
| ShortInfo, ID13, ID15 | DCC-A replies: the decoder's description, its logon state, its unique ID |
| Runner, driver | The Python program that runs scenarios, and the module that talks to one command station |
| Profile | The section of `decoder-railcom.toml` that describes one decoder under test: address, free addresses, CVs that may be written |
| Scenario | One JSON file: a sequence of steps, each a packet to send and the reply to expect |
| Step | One send and one expected reply, with its clause and its level |
| Level | `mandatory`, `advisory` or `optional`: the strength of the clause, from the German wording (muss, soll, kann) |
| `FAIL`, `DEVIATION` | A mismatch on a mandatory step, which fails the run; a mismatch on an advisory step, which is recorded only |
| Reading | One of the ways an unclear clause can be understood; `docs/reference/coverage.md` lists them under U ids |
| Depth | A field of the scenario: `triage`, `light` or `full`; how much of the suite a run covers |
| Status | A field of the scenario: `firm` gives verdicts, `tentative` records a reading of an unclear clause |
| Layer | A `--layer` value: `triage`, `light` or `full` selects by depth; `tentative` adds the tentative scenarios |
| Area | The folder a scenario is in, under its standard: `rcn-217/pom/`, `rcn-218/logon/` and so on |
| Macro | A pattern such as `{SYM:0,*}` that stands for one datagram in an expected reply |
| Cite | A step's reference to a standard, edition, clause and a few words of what the clause requires |
| Invariant | A rule every cutout must keep whatever the step was for, such as valid 4/8 codes |

## One scenario step and one reply

This section shows how the tests work by example. This step is from
`scenarios/rcn-217/pom/pom-read.json`. It reads CV8 from the decoder
under test:

```json
{
  "name": "read CV8: value in channel 2",
  "send": {"packet": "$A E4 07 00", "repeat": 1},
  "expect": {"ch2": "{DG}*{SYM:0,*}{DG}*"},
  "cutout_window": 10,
  "level": "mandatory"
}
```

`$A` is the decoder's address from the profile. `E4` is the POM read
instruction (`1110-01VV`). `07 00` is CV8 (the CV number less one).
The expected reply is a channel 2 that holds one ID 0 datagram with
any value, with any other datagrams around it, in one of the next ten
cutouts. Packets carry no XOR check byte here; the driver or the
command station adds that byte, so a logic-analyser capture shows one
more byte than the scenario.

A decoder at address 3 answered this step on 2026-10-29. The run
wrote two cutouts to `vectors.jsonl`, one line each (some fields left
out for room; `docs/reference/output-formats.md` lists them all):

```json
{"request": "03E40700", "repeat": 1, "cutout": 1,
 "packet": "03E40700", "ch1": "99A5", "ch2": "0FF0",
 "framing_error": false, "matched": false, "verdict": "PASS"}
{"request": "03E40700", "repeat": 1, "cutout": 2,
 "packet": "033F95", "ch1": "A3AC", "ch2": "A9B4",
 "framing_error": false, "matched": true, "verdict": "PASS"}
```

Reading the bytes with the RCN-217 4/8 code table: the first cutout
follows the POM packet itself. Channel 1 carries `99 A5`, the ADR2
datagram (ID 2, data 3, the address). Channel 2 carries `0F F0`, two
ACK codes, which RCN-217 5.1 allows as "received, not yet processed".
The second cutout follows the next speed packet `03 3F 95` to the
same loco, which the runner sent to fill the step's window. Channel 1
carries `A3 AC`, ADR1 (ID 1, data 0). ADR1 and ADR2 alternate.
Channel 2 carries `A9 B4`: ID 0 with data `0x91` = 145, the maker
code, which is what CV8 holds. The step
passed on the second cutout, because RCN-217 5.1.1 says the value may
come later. In the file, `verdict` is the step's result and is the same on
every line of the step; `matched` marks the one cutout that satisfied
the pattern.

So a scenario is a template: a packet and a pattern for the reply,
since a CV value or a unique ID cannot be known in advance. The
`vectors.jsonl` file of a run holds the literal bytes the run saw.
No vectors file from a real decoder is published here yet.

## How to read a scenario

| Token | Meaning |
| ----- | ------- |
| `send.packet` | The DCC bytes to put on the rails, address first, in hex, without the XOR check byte; the driver or the station adds that byte |
| `send.repeat` | How many copies of the packet to send; an idle packet goes between two copies, except for DCC-A packets |
| `expect.ch1`, `expect.ch2` | The pattern each channel of the cutout must match; a channel left out is not checked |
| `$A`, `$E`, `$BRD`, ... | A value from the decoder profile or the run, filled in before the send; `$A` is one byte for a short address, two for a long one (`docs/reference/scenario-format.md`, "The $ parameters") |
| `{SYM:id,data}` | One datagram with that 4-bit ID and 8-bit data; inside the braces `*` means any data |
| `{DG}` | Any one datagram, or an ACK or NACK code; `{DG}*` around a required datagram allows anything else in the channel |
| `{ACK}`, `{NACK}`, `{CODE}` | One ACK byte, one NACK byte, one valid 4/8 byte |
| `*`, `+`, `{n}` after a token | Regular-expression repeats: any number, one or more, exactly n |
| `""` | Silence: the channel holds no bytes |
| `cutout_window` | How many cutouts to watch for the reply, counting the packet's own cutout as the first |
| `capture: "cv:M"` | Store the CV value from the matched reply as `$M` for later steps |
| `cites`, `level` | The clause the step checks, and `mandatory`, `advisory` or `optional` |
| `id` | The step's stable key in results and reports: the scenario name and a number, `pom-read-03`; a number is never reused |
