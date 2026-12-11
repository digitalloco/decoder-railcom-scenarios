# Decoder RailCom Scenarios

**Disclaimer.** This is an independent project. It is not affiliated
with, endorsed by or approved by the RailCommunity, the NMRA, or any
decoder or command station maker. The scenarios are one engineer's
reading of the published standards. The standards themselves are the
only authority on what a decoder must do.

This repository holds scenarios for the RailCom replies of DCC
decoders, the decoder in the loco or at the track that receives DCC
and answers over RailCom. It does not test RailCom receivers or
detectors. A scenario sends a DCC packet on the rails and
checks the bytes the decoder sends back in the RailCom cutout. Every
check cites the clause of the standard that it checks. The
standards are RCN-217 (RailCom) and RCN-218 (DCC-A) from the
RailCommunity, with RCN-211, -212, -213, -214 and -225 for the
packets sent.

Phil Claridge (digitalloco) wrote the scenarios and the runner, with
some AI assistance.

**Status: a draft for review.** The scenarios have run on one bench,
against two decoders from two makers, through a ZIMO KLUG and a
DCC-EX command station. No results file is published here, and no
decoder model or firmware version is named. The RailCommunity has not
yet been asked about the open points.

## Open for review

The scenarios run, but the judgements in them are one reader's, made
from the German text without knowing what the authors meant. Three
kinds of judgement are open, and a comment on any of them from a
decoder developer is worth more than another scenario:

1. **The level of each step.** A step is `mandatory`, `advisory` or
   `optional`, taken from the wording of the clause (muss, soll,
   kann). Only a mismatch on a mandatory step is a `FAIL`. A level
   may be wrong: a clause may be stricter or looser in practice than
   its wording suggests.
   [`docs/reference/catalogue.md`](docs/reference/catalogue.md)
   shows the level and the clause of every step.
2. **The unclear clauses.**
   [`docs/reference/coverage.md`](docs/reference/coverage.md),
   "Points where the standard is unclear", lists the clauses that
   can be read more than one way, each with a U id and the readings
   found. A reading may be missing, and a point may not be unclear at
   all to someone who knows the intent.
3. **What a run reports.** [`docs/verdicts.md`](docs/verdicts.md) defines the seven
   verdicts on one page. The names, the meanings and the question of
   what counts against a decoder are all open: for example, whether
   silence should be its own verdict (`NO_REPLY`), and what a run
   should report for a required command that a decoder does not
   implement.

Comments, corrections and disagreements are welcome as GitHub issues,
or by email to <phil@claridge.co.uk>. A one-line note is enough: "step
X should be advisory, because ...".

## Quick start

The scenarios run on either of two command stations: a ZIMO KLUG, or
a test station that speaks the open test-station protocol over TCP.
Either way the decoder is at address 3, with RailCom on (CV29 bit 3,
and on most decoders CV28 bits 0 and 1) and, for the DCC-A scenarios,
automatic logon on (CV28 bit 7).

### Getting the code

Python 3.12 or newer is needed, and this repository:

```bash
git clone https://github.com/digitalloco/decoder-railcom-scenarios
cd decoder-railcom-scenarios
python3 -m venv .venv
.venv/bin/pip install pyserial==3.5
```

pyserial is the only dependency. On Windows the venv line is
`py -3 -m venv .venv`, the pip line
`.venv\Scripts\pip install pyserial==3.5`, and the script below is run
as `.venv\Scripts\python run_scenarios.py`. On Debian and Ubuntu
`python3 -m venv` needs the `python3-venv` package first
(`sudo apt update && sudo apt install python3-venv`; on a new
install the update is needed). A venv is tied to the folder it
was made in: after moving or renaming the folder, delete `.venv` and
make it again.

### With a ZIMO KLUG

The KLUG is ZIMO's USB decoder-loading tool, used as sold, with the
decoder in one of its sockets. Plug it in and run:

```bash
.venv/bin/python run_scenarios.py
```

The script finds the KLUG by its USB id. On Linux the user must be in
the group that owns `/dev/ttyACM0` (`dialout` on Debian and Ubuntu):
`sudo usermod -aG dialout $USER`, then log in again.

### With a test station

A test station that speaks Part 1 of the open test-station protocol
([`docs/test-station-protocol.md`](docs/test-station-protocol.md))
over TCP is named by its address:

```bash
.venv/bin/python run_scenarios.py --station 192.168.1.50
```

The TCP port is 2561 unless given as `HOST:PORT`. The station must
push a `C` line for every cutout and must put no packets of its own
on the track besides idle packets: the script sends every packet to
the decoder itself. The run
folder also holds `wire.log`, every line to and from the station; a
station builder who sends that folder sends everything needed to
read the run line by line and to play it back
([`docs/running.md`](docs/running.md)).

### What a run does

The script reads the identity CVs of the decoder, runs the scenarios
and prints one line per scenario. A default run takes about six
minutes on a KLUG and less on a faster station. **The motor of a
loco decoder runs at speed 20 for the whole run.** The run writes
CV105, CV31, CV32 and CV28, and writes each original value back
([`docs/scenarios.md`](docs/scenarios.md), "Scenarios that write
CVs"). At the end the script prints every mandatory failure with
the clause it cites, the packet sent, the reply expected and the
reply seen. Each run writes a folder:

```text
runs/20261106-000702-maker145-decoder/log.txt       every step and cutout
runs/20261106-000702-maker145-decoder/results.json  the same as data
runs/20261106-000702-maker145-decoder/vectors.jsonl every cutout as sent/reply
runs/20261106-000702-maker145-decoder/wire.log      every line to and from a station
runs/latest.txt                                     the newest run folder
```

[`docs/verdicts.md`](docs/verdicts.md) says what each verdict
means; `ABSENT` and `NOT_RUN` are not failures. The scenarios have
run on macOS, on Windows 11 and on Ubuntu 26.04, the last two on ARM.
[`docs/running.md`](docs/running.md) has the options, the serial
port of the KLUG on each system, other command stations and the
`decoder-railcom` command.

## What is here

| Path | What it is |
| ---- | ---------- |
| [`run_scenarios.py`](run_scenarios.py) | The quick start |
| [`scenarios/`](scenarios/) | Seventy-nine scenarios, one JSON file each, in one folder per standard and area |
| [`docs/scenarios.md`](docs/scenarios.md) | The scenarios by area, one line each |
| [`docs/verdicts.md`](docs/verdicts.md) | What each verdict means |
| [`docs/running.md`](docs/running.md) | Runs beyond the quick start |
| [`docs/test-station-protocol.md`](docs/test-station-protocol.md) | A simple open protocol for DCC test stations, draft |
| [`docs/reference/`](docs/reference/) | Reference for scenario authors and reviewers (below) |
| [`src/decoder_railcom/`](src/decoder_railcom/), [`tests/`](tests/) | The runner, and offline tests that need no bench |

The four documents in `docs/` are enough to run the scenarios and read
the results. `docs/reference/` holds the detail behind them:

| Path | What it is |
| ---- | ---------- |
| [`reading-a-scenario.md`](docs/reference/reading-a-scenario.md) | The words used, one step followed to the bytes, the notation |
| [`catalogue.md`](docs/reference/catalogue.md) | Every scenario step by step: packet, expected reply, level, clauses; generated |
| [`coverage.md`](docs/reference/coverage.md) | The requirements of the standards, the scenario for each, and the unclear points |
| [`scenario-format.md`](docs/reference/scenario-format.md) | The file format in full |
| [`clause-index.md`](docs/reference/clause-index.md) | Every clause cited, with the scenarios that cite it; generated |
| [`output-formats.md`](docs/reference/output-formats.md) | The files a run writes |
| [`controllers.md`](docs/reference/controllers.md) | The controller interface; adding a driver |

Results from a run name a real decoder and its firmware. They are
not kept in this repository: `runs/` is git-ignored. `make pdf`
builds the documents as two PDFs for reading on paper (needs pandoc
and xelatex).

## Not yet

- Numeric checks on more decoded values.
- Timing in seconds where the standard gives it, beyond the 0.5 s
  for a CV read or write.
- Checking the preconditions on the decoder before a run; for now
  the decoder profile states them.
- Drivers for other command stations.
- A published set of literal vectors from one decoder.

## Standards, copyright and trade marks

The RCN standards are copyright RailCommunity e.V. They are not
reproduced here. Each cite gives a clause number as a pointer and a
few English words of paraphrase for the reader's orientation. The
German text at <https://normen.railcommunity.de/> is the authority,
and a reader who wants to check a step needs that text. No table of
the standards is copied as a table; the 4/8 code table in
`src/decoder_railcom/code.py` follows from the rule that every code byte
has four 1 bits. "RailCom" is a trade mark of Lenz Elektronik GmbH;
the word is used here only to name the protocol. The KLUG driver
speaks the `DCC_EIN` text protocol that ZIMO Elektronik publishes at
<https://github.com/ZIMO-Elektronik/ULF_DCC_EIN> under MPL-2.0; the
driver takes its command and reply formats from that documentation
and uses none of its code. "ZIMO" and "KLUG" name that company's
product. This project has no affiliation with ZIMO Elektronik.
"DCC-EX" and "EX-CSB1" name the software and the command station of
the DCC-EX project, with which this project has no affiliation. The
NMRA is not involved in this project.

## Licence

The scenarios and the documentation (`scenarios/`, `docs/`, this
file) are CC BY 4.0. Every other file is code or configuration and
is MIT. `LICENCE` has the MIT text; [NOTICE.md](NOTICE.md) says which
files carry which licence, with the link to the CC BY 4.0 text and
the third-party notices; `scenarios/LICENCE` repeats the CC BY 4.0
terms for a reader who takes only the scenario files. The licences cover this repository's
own text and code only, not the standards it cites. The files a run
writes belong to whoever made the run, with no condition.

The licences are meant to be wide enough to allow commercial use,
for example by a decoder maker in its own test set. Contributions of
tests are welcome in either form: a simple email ("could you write a
test for ...") or an updated or new scenario JSON file. A
contribution is accepted under the same licences.
