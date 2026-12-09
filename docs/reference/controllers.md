# Controllers

A scenario sends DCC packets and reads RailCom cutouts; it does not
know which command station does the work. A driver in
`src/decoder_railcom/drivers/` is the only code that speaks a station's
protocol, and the interface between the two is small on purpose, so
that matching a reply to its request is done once, in the core, for
every station.

## The interface

`drivers/base.py` defines it.

| Member | Does |
| ------ | ---- |
| `describe()` | Name, transport and firmware build for the results file |
| `send(packet, repeat)` | Puts the packet, without its XOR byte, on the rails `repeat` times back to back; raises `ControllerError` if the station refuses it |
| `mark()` | A cursor at the next cutout to happen |
| `cutouts(since)` | Every cutout from the cursor, oldest first, silent ones included, and the cursor to continue from |
| `power_cut(seconds)` | Takes the track power off for that long and puts it back, with RailCom still on |
| `lost()` | Cutout records the station has reported lost so far; 0 from a driver that cannot tell |
| `close()` | Leaves the bench as the driver's options say |

A `Cutout` is the DCC packet before it (without XOR), the bytes heard
on channel 1 and on channel 2 (empty for none), and a framing-error
flag. The cursor is opaque: a ring sequence number for DCC-EX, an
index into the driver's own buffer for a streaming transport. The
driver never filters by address and never looks for the sent packet;
the core reads forward from the cursor until it sees the packet it
sent, then takes the cutouts after packets to the same address, which
is why `cutouts` must return everything in order and `mark` must be
taken before `send`.

Bench housekeeping is a driver option, not part of the interface.
The `drive` setting in the `[controller]` table of `decoder-railcom.toml`,
or `--drive ADDR:SPEED` (default `3:20`, `none` to leave it), tells a
driver that can keep a loco running to do so on open and
on close; a scenario never relies on it, because it sends every
packet it needs itself. A late reply is counted in cutouts to the
address, and it does not matter whether the scenario or the driver
sent the packets before those cutouts.

## ZIMO KLUG over USB serial, `zimo-klug`

`drivers/zimo_klug.py`. The KLUG is ZIMO's USB tool for loading
decoder firmware and sound. It has a stabilised 10 V track output, a
RailCom receiver and sockets for a bare decoder, and its firmware
speaks ZIMO's published `DCC_EIN` protocol (MPL-2.0,
<https://github.com/ZIMO-Elektronik/ULF_DCC_EIN>): `senddcc` puts a
raw packet on the rails and `sendbidi` returns the RailCom bytes
heard. Nothing is modified; the KLUG is used as sold. The device
appears as a USB serial port (`/dev/ttyACM0` on Linux,
`/dev/cu.usbmodem...` on macOS, `COMn` on Windows), which is the
`host` setting; the port number is not used. The driver talks to it
through pyserial on every system, and falls back to a termios port on
Linux and macOS when pyserial is not installed; `run_scenarios.py`
finds the port by the KLUG's USB id (vendor 1FC9, product 81C1).

The KLUG reports a cutout only when something was heard in it. The
driver therefore sends one packet at a time and waits up to 40 ms for
its `sendbidi` line; on the bench every line followed its own packet
within 18 ms, so a packet with no line had a silent cutout, and the
driver records it as one. Each line names the address of the packet
it answers; a line for another address is a late line for an earlier
packet (seen once in about 700 steps), so the driver skips it, waits
on for the packet's own line, and counts it for the end of the run.
The KLUG also drops
the mode after a few seconds without a packet and does not refresh a
loco by itself, so the driver runs a thread that sends the `drive`
loco's speed packet between scenario packets; those cutouts go into
the stream like any other, which is what keeps late replies
countable. With `drive = "none"` the thread sends an idle every two
seconds instead, whose cutout the KLUG never reports.

| Interface | KLUG |
| --------- | ---- |
| open | `RESET`, so a run that was killed has not left the mode on; `PING` for the version; `DCC_EIN` (answered `OK`); 2.2 s for the track to come up; then the refresh thread |
| `describe` | The `PING` answer, such as `KLUG v0.3.6 hB` |
| `send` | `senddcc` with the XOR byte added, one packet per copy, each waited for; a packet over 17 bytes is refused |
| `mark` | The length of the driver's own cutout list |
| `cutouts` | The list from the cursor; silent cutouts are the packets that drew no line |
| `power_cut` | `RESET` (track off), the wait, `DCC_EIN`, 2.2 s |
| close | The thread stops, then `RESET`, which leaves the track off |

Limits found so far. These come from the published `DCC_EIN`
documentation and from bench use. They have not been checked with
ZIMO, and the KLUG may well offer more than this driver uses. As used
here, the driver has found no way to: report the cutouts of the
KLUG's own idle packets (the core never reads those); flag a framing
error (`framing_error` is always false); control the preamble, the
cutout or the packet spacing, so future tests of cutout timing and
deliberately bad bits will need another station; or set a track
voltage other than 10 V. It
runs 50 to 60 packets a
second in lockstep, so a 5,000-cutout window takes about ninety
seconds. At that pace the KLUG puts one of its own idle packets
between every two packets the driver sends, the copies of a `repeat`
burst included (seen on an oscilloscope). An idle is not a
packet to the decoder, so the two-copy rule for a write (RCN-214)
still holds, but "back to back" on the KLUG means with an idle
between.

## DCC-EX over TCP, `dccex-tcp`

`drivers/dccex_tcp.py`. The driver needs three things that a DCC-EX
production release lacks. The first is packets of up to 15 bytes in
`<M>`, which is pull request #574 on
<https://github.com/DCC-EX/CommandStation-EX>, merged into the
development line on 16 November 2026 and in development releases from
5.9.23; pull request #573 in the same releases corrects the cutout
timing on the ESP32. The second is a RailCom reader that records
every cutout in a ring and serves it with `<J RC>`, `<J RC n>` and
`<C RC EMPTY>`. The reader is in the public branches `railcom-gates`
and `railcom-uart-reader` of the author's fork,
<https://github.com/digitalloco/CommandStation-EX>, and needs a small
hand-built receiver card on an EX-CSB1, described at
<https://digitalloco.com/csb1-railcom-reader/>. The third is a repeat
count `n` in `<M n b...>`, a small change on the author's bench build
that is not yet public. Stock DCC-EX ignores the first value of `<M>`
and sends every packet a fixed number of times, so a run on public
code sends each packet that many times whatever the scenario asks;
how the scenarios fare on that has not been tested. The command
names are provisional and have not been agreed with DCC-EX, and the
author is in discussion with the DCC-EX community about RailCom
support.

The reader's record is one line per cutout: a sequence number, the
DCC packet bytes with their XOR byte, the channel 1 bytes, the
channel 2 bytes and a framing flag. `<J RC>` returns the newest
sequence number; `<J RC n>` returns every record after `n`;
`<C RC EMPTY ON>` makes the reader record silent cutouts too.

| Interface | DCC-EX |
| --------- | ------ |
| open | `<C RC EMPTY ON>` so silent cutouts are recorded; `<= A RAILCOM>`, `<1 A>`, `<t addr speed 1>` |
| `describe` | `<s>`, the `<iDCC-EX ...>` line |
| `send` | `<M n b...>`; `<X>` in the reply is a refusal; `n` is honoured only on the bench build |
| `mark` | `<J RC>`, the trailer's `last` |
| `cutouts` | `<J RC n>` with `n` modulo 32768; one reply is capped at about 3 kB, so the core keeps polling from the returned cursor; the XOR byte is stripped from `pkt` |
| `power_cut` | `<0 A>`, the wait, `<1 A>`; RailCom stays on |
| close | The open commands again, then `<C RC EMPTY OFF>` |

The station puts an `<M>` packet on the rails some 20 to 25 cutouts
(about 0.35 s) after the command, which is why the core looks for
the packet rather than counting from the command. A USB driver for
the same fork is planned; it would stream `<C RC STREAM ON>` into a
buffer and serve cursors from that.

## A station with the open test-station protocol, `test-station`

`drivers/test_station.py`. The open test-station protocol is a plain
ASCII line protocol for any DCC test station, a draft open to
comment: `docs/test-station-protocol.md`. The driver speaks Part 1
of it, level 1, over TCP, the one transport built so far. The station
takes four commands, each answered `OK` or `ERR`, and pushes one `C`
line for every cutout, silent ones included: a sequence number, the
id of the `SEND` that put the packet on the track (or `-`), the
packet with its XOR byte, the raw channel 1 and channel 2 bytes, and
flags. The station sends nothing of its own except its background
packet, which the driver sets.

| Interface | Protocol |
| --------- | -------- |
| open | `HELLO 1`, sent once more if not answered in 1.5 s; `IDLE` with the `drive` speed packet and its XOR byte, or `IDLE -` |
| `describe` | The `HELLO` reply: `name`, `fw`, `caps` |
| `send` | `SEND <id> <n> <hex>`, the driver adding the XOR byte to the packet; the reply must carry the id; `ERR` is a refusal; after `ERR ... BUSY` the same command again after the next record, for up to 3 s |
| `mark` | One past the last `C` record received |
| `cutouts` | The `C` records received from the cursor on; the XOR byte is checked and stripped |
| `power_cut` | `PWR <ms>`; the reply comes when the power is back |
| `lost` | The records missing in gaps in the sequence number, and the `C` lines that did not parse |
| close | `IDLE -` |

`host` is a TCP host name or address, with `port`, or
`replay:<run>/wire.log` to play a recorded run back
(`docs/reference/output-formats.md`, "wire.log"). A reader thread takes every
line as it comes and sorts it into replies and records. The sequence
number is 16 bits; the driver counts on past 65535 for its cursor.
A gap in it means the station dropped records, and a `C` line that
does not parse is counted the same way: the driver warns on the
console and in the wire log, and the runner makes every step during
which records were lost an `ERROR`, since a lost record may be the
one the step depended on. The count is in `results.json`. A link
that fails, or a replay that parts from its recording, stops the run
(`stopped` in `results.json`); no further step could be sent.

`tests/fake_station.py` is a station in software that speaks the same
level 1, used by the tests over the driver's link interface and over
TCP.

## Adding a driver

1. Write `src/decoder_railcom/drivers/<name>.py` with a class that has
   the seven members above. Keep every protocol detail of the station
   in that file: command syntax, sequence numbers, buffer limits,
   byte order, what counts as a refusal. `zimo_klug.py` (serial) and
   `dccex_tcp.py` (TCP) are the patterns.
   `open_controller(name, host, port, drive, wire)` in
   `drivers/__init__.py` maps the configured name to the class; `host`
   carries a TCP host or a serial device path, and a driver that needs
   more extends the arguments. `wire` is the run's wire log
   (`drivers/wire.py`): write every line sent and received to it
   before parsing, so a run can be diagnosed from its folder.
2. Make `cutouts` honest about silence. Every cutout must be
   reported, including those with no bytes, or the runner cannot
   tell a decoder that stayed silent from a cutout that never
   happened; a station that does not record silent cutouts needs
   that switched on, or cannot be used.
3. Strip what the station adds. `packet` is the DCC packet as the
   scenario sent it, without the XOR byte and without preamble; the
   runner matches it byte for byte against what it sent.
4. Register the name in `drivers/__init__.py`, in `DRIVERS` and in
   `open_controller`, and add any options it needs to the runner's
   argument parser; keep them out of the core.
5. Test it offline against `tests/fake_controller.py` as a pattern
   for what the runner expects, then on a bench with
   `scenarios/rcn-217/channel-2/speed-dyn.json`, which only sends a speed packet.
   `pom-read` then checks that a reply arriving in a later cutout is
   found; `dcca-logon-enable` that a reply in the sent packet's own
   cutout is.

What a driver need not do: filter by address, look for the sent
packet, decode anything, time anything, or know what DCC-A is.

Everything the runner writes goes under `runs/`, which is
git-ignored, so a driver can be written and run from a clean
checkout without touching anything tracked; `--out` moves the run folder.

## A decoder in software, no track

A decoder maker can run the scenarios in continuous integration
against the decoder firmware in a simulator or test harness, with no
command station and no rails. The controller interface does not
assume a track: a driver for that case feeds each packet to the
firmware under test, collects what it would have put on the rails in
the cutout, and serves those as `Cutout` values from an in-memory
list, with the list index as the cursor. `tests/fake_controller.py`
is exactly that shape, scripted rather than simulated, and is the
starting point. Such a driver can return at once from every call;
the runner's timeouts only come into play when a packet or a cutout
never arrives.

Two things to get right. The decoder's RailCom output must be
presented as the bytes a receiver would see, after the 4/8 encoding,
channel 1 and channel 2 apart, since that is what the vectors and
the patterns are written in. And the harness must produce a cutout
after every packet, silent or not, including any refresh packets the
simulated station sends between steps, because a late reply is
counted in cutouts to the address. Give the build a decoder profile
in `decoder-railcom.toml` with `drive = "none"` in the controller table,
name the firmware with `--firmware` so each build's results say which
it was, and use the exit status (`../verdicts.md`).
