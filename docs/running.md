# Running the Scenarios

The README has the quick start. This page has the rest: what the
quick start does, what a command station must offer, and the
`decoder-railcom` command for a run beyond the quick start.

## What the quick start does

The script finds the KLUG by its USB id, or opens the test station
named by `--station` (below). It first runs the `identify`
scenario (`scenarios/rcn-225/identity/`), which reads the decoder's
identity CVs and its DCC-A id and then switches the track power off
and on; the values name the results folder and set the facts other
scenarios need. It runs the other scenarios and prints one line per
scenario. Three
scenarios that take several minutes each (`dyn-variables`,
`reply-soak`, `dcca-address-sweep`) are left out unless `--slow` is
given, or one of them is named; with `--slow` they run last. While
a scenario runs, the line shows a bar of the steps done and the seconds
elapsed; some steps wait for thousands of cutouts and take a minute
or two. At the end it prints a summary by area: every mandatory
failure, the clause it cites, the packet sent, the reply expected and
the reply seen. A default run takes about six minutes, and about
twenty with `--slow`. The motor of a loco decoder runs at speed 20
for the whole run. A late reply, such as a POM
value, comes only in the cutout after a later packet to the same
decoder, so the runner keeps sending speed packets. Ctrl-C ends the
current step, writes back any CV the scenario changed and leaves a
complete log. A KLUG then switches the track off. A test station
goes back to the DCC idle packet, so the motor stops, and the track
stays on.

The script names the run folder from CV8, the maker code, because
it has no decoder profile; `maker145` is CV8 = 145. Give a scenario,
an area or a standard by name to run only that. `--address` sets
another decoder address and `--port` the KLUG's serial port:

```bash
python3 run_scenarios.py pom-read
python3 run_scenarios.py rcn-218/logon
python3 run_scenarios.py rcn-225
python3 run_scenarios.py --address 1234 --port /dev/ttyACM0
python3 run_scenarios.py --slow
python3 run_scenarios.py --station 192.168.1.50
python3 run_scenarios.py --station 192.168.1.50:2561 pom-read
python3 run_scenarios.py --station replay:runs/<run>/wire.log
```

`--station` runs the quick start on a test station that speaks Part 1
of the open test-station protocol (`docs/test-station-protocol.md`)
over TCP instead of a KLUG: a host name or address, with the TCP port
after a colon (2561 if none is given). The station must push a `C`
line for every cutout and must not put packets of its own on the
track besides the background packet the script sets. Everything
else is the same as with a KLUG, and the run folder also holds
`wire.log`, every line to and from the station, from the first
`HELLO` on. A run that stops before the decoder is identified still
leaves its wire log, in `runs/<date-time>-not-run/`.

A station builder who sends the run folder sends everything needed to
read the run line by line and to play it back exactly:
`--station replay:<run>/wire.log` runs the same scenarios with the
same settings and seed, all read from the log, against the recording
instead of a station (`docs/reference/output-formats.md`,
"wire.log"). `--seed` gives the seed for a new run. After a step's
power cut the script waits 3 s before the next packet, because a
decoder needs time to start (`power_up_s`,
`docs/reference/scenario-format.md`).

`docs/verdicts.md` says what each verdict means; `ABSENT` and
`NOT_RUN` are not failures. The script has no other options. The
`decoder-railcom` command below has the rest: another command station,
a decoder profile with more facts, the step-by-step console output.

On Linux the KLUG appears as `/dev/ttyACM0`, and the user must be in
the group that owns it (`dialout` on Debian and Ubuntu, `uucp` on
Arch): `sudo usermod -aG dialout $USER`, then log in again. On macOS
it is `/dev/cu.usbmodem...`; on Windows a `COM` port. The script
finds the port by USB id on every system. The scenarios have run
on macOS, on Windows 11 and on Ubuntu 26.04, the last two on ARM.

## What you need

The runner needs a command station that sends any DCC packet on
request, and a RailCom receiver that reports the raw bytes of channel
1 and channel 2 for every cutout, silent cutouts included. There are
three drivers. The first drives a ZIMO KLUG, ZIMO's USB
decoder-loading tool, as sold, through its published `DCC_EIN`
serial protocol: any KLUG with a decoder in one of its sockets can
run every scenario here (`docs/reference/controllers.md`). The KLUG was chosen
only because it was the first simple off-the-shelf device found that
could run the tests. Future scenarios on
cutout timing or bad bits will need another station. The second
driver talks to a DCC-EX EX-CSB1 over TCP. That station runs the
DCC-EX development line with a small hand-built RailCom receiver
card, described at <https://digitalloco.com/csb1-railcom-reader/>,
and the author's public RailCom reader branches; one small
change, a repeat count for raw packets, is still only on the
author's bench build (`docs/reference/controllers.md`). The third driver talks
to any test station that speaks the open test-station protocol,
`docs/test-station-protocol.md`, over TCP; the
protocol is a draft, written so that a station builder can offer it
alongside a station's own interface. As far as the author has found, a
Z21, a BiDiB system or an ECoS reports decoded addresses and CV
values, not the raw bytes of each cutout; a correction is welcome.
The author would welcome details of other controllers that could
run these tests, and also of controllers that can send DCC as direct
bit sequences rather than byte sequences, to allow tests with illegal
or corrupted DCC traffic.

A decoder maker has a third route: a driver for a decoder simulator,
with no track at all (`docs/reference/controllers.md`, "A decoder in
software, no track").

## Running the harness

This section is for a run beyond the quick start: another command
station, several decoder profiles, or the step-by-step console
output. Python 3.12 or newer, with pyserial as the one dependency.
Before a run, the decoder must
be at the address in its profile with RailCom on (CV29 bit 3; on most
decoders CV28 bits 0 and 1 as well). The runner does not check these
settings. Set them before the run.

Without a KLUG or a command station, three things still work from a clean
checkout: `decoder-railcom --check` validates the scenarios, `pytest`
runs the offline tests against a scripted controller, and the
scenario files can be read as a test specification.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
cp decoder-railcom.example.toml decoder-railcom.toml            # then edit it
.venv/bin/decoder-railcom --check scenarios/        # validate only
.venv/bin/decoder-railcom --layer triage scenarios/ # a few minutes
.venv/bin/decoder-railcom scenarios/                # the full layer
.venv/bin/decoder-railcom scenarios/rcn-217/pom/    # one area
```

`--layer` picks how much to run. `decoder-railcom --layer triage
scenarios/` runs the 25 triage scenarios in a few minutes.
`--layer light` adds the 35 light scenarios. The default, `full`,
adds the five full-depth scenarios and drops `dyn-variables-lite`,
which `dyn-variables` replaces. `--layer tentative` runs everything,
as the quick start does (`docs/reference/scenario-format.md`, "Depth and
status").

The runner reads `./decoder-railcom.toml`, or the file given with
`--config`. What a scenario cannot know goes in that file: how to
reach the station, and a profile of each decoder under test with its
address, an address no decoder on the track uses, a CV that may be
written, and the facts about its settings that some scenarios depend
on, such as CV28 bit 4 (`docs/reference/scenario-format.md`, "The file").
`decoder-railcom.example.toml` explains every key. `--decoder NAME` picks
a profile when there are several. The command line overrides the
station keys (`--controller`, which is the file's `driver` key,
`--host`, `--port`, `--drive`) and the decoder keys `--address`,
`--maker`, `--model`, `--firmware` and `--did`. The other profile
keys have no command-line form. `--help` lists every option.

**The runner moves a loco by default.** On open, the driver switches
the track on and sends speed 20 to the address in the controller
table's `drive` setting; the KLUG driver repeats that packet between
scenario packets. The default is `drive = "3:20"`: address 3, speed
20, even when the profile gives another address. A decoder must keep
being addressed for a late reply to arrive, which is why the runner
does this. Before the first
run, set `drive` to the address of the decoder under test. For a
bench where nothing may move, set `drive = "ADDR:0"` with the
decoder's own address and `speed = "3F 80"` in the profile, so that
every speed packet is a stop. `drive = "none"` leaves the station as
it is.

Each run writes a folder `runs/<date>-<time>-<maker>-<model>/`
(`20261029-113549-Maker-Model`, spaces in names become underscores)
with `log.txt`, `results.json`, `vectors.jsonl` and `wire.log`, the
last of which holds every line to and from the command station
(`docs/reference/output-formats.md`); `--out` moves the folder. A
run ends with its verdicts by decoder feature
(`docs/reference/scenario-format.md`, "Features"). A run publishes nothing.
The author keeps a table of decoder features on digitalloco.com, and
the option `--summary ... --website-row` turns recorded results into
a suggested row for that table. Nothing from a run goes into the
table without the agreement of the decoder's maker.
`decoder-railcom --summary runs/*/results.json` gives the same summary
over runs already recorded for one decoder. Every cutout seen is
also checked against the invariants (`docs/reference/scenario-format.md`,
"Invariants").

The exit status is 0 with no failed step, 1 on a `FAIL`, an `ERROR`
or a mandatory invariant finding, 2 on a scenario or configuration
that does not load, and 130 after Ctrl-C, so a run can gate a build.
`DEVIATION`, `ABSENT`, `NO_REPLY` and `NOT_RUN` never fail a run. A
clean exit therefore does not prove everything. A decoder that stays
silent gives `NO_REPLY`, not `FAIL`. Reply windows are counted in cutouts,
not seconds, with one exception: a CV read or write is watched for
the 0.5 s RCN-217 allows (`docs/reference/scenario-format.md`, "Reply time").
A step whose profile value is missing is `NOT_RUN`. Read the
summary, not only the exit code. When every step is `NO_REPLY` or
`ERROR`, suspect the bench before the decoder.

The runner draws two station IDs and a session ID for each scenario,
so that every DCC-A scenario starts from a fresh logon (RCN-218 7.1).
They come from a seed that is printed, and `--seed` repeats a run
exactly.
