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
| `send(packet, repeat)` | Puts the packet, without its XOR byte, on the rails `repeat` times back to back; raises `ControllerError` if the station refuses it. The runner calls it with more than one copy only for DCC-A packets: the copies of any other packet go one call each, with an idle packet between |
| `mark()` | A cursor at the next cutout to happen |
| `cutouts(since)` | Every cutout from the cursor, oldest first, silent ones included, and the cursor to continue from |
| `power_cut(seconds)` | Takes the track power off for that long and puts it back, with RailCom still on |
| `lost()` | Cutout records the station has reported lost so far; 0 from a driver that cannot tell |
| `close()` | Leaves the bench as the driver's options say |

A `Cutout` is the DCC packet before it (without XOR), the bytes heard
on channel 1 and on channel 2 (empty for none), and a framing-error
flag. The cursor is opaque: the station's sequence number counted on
for the test-station protocol, an index into the driver's own list
for the KLUG. The
driver never filters by address and never looks for the sent packet;
the core reads forward from the cursor until it sees the packet it
sent, then takes the cutouts after packets to the same address, which
is why `cutouts` must return everything in order and `mark` must be
taken before `send`.

The scenarios need packets to the decoder's address after their own.
A step is judged on a window of cutouts after packets to its address,
and most steps send one or two packets and ask for a window of ten or
more; a decoder may also answer a CV read in the cutout after the
next packet to its address (RCN-217 5.1.1). The runner sends those
packets itself. After a step's own packets it sends a speed packet to
the step's address for each cutout the window still lacks, each with
an idle packet before it, and no more; between steps the station
sends idle packets only (`scenario-format.md`, "How a window is
judged"). The decoder therefore sees the same stream on every
station, apart from idle packets that a station adds.

A driver must send nothing to a vehicle address unless the runner
asks for it. A station that refreshes a loco of its own, or a driver
that keeps one running, would add cutouts to the window that the
runner did not count and change what the decoder sees between steps.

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
the mode after a few seconds without a packet, so the driver runs a
thread that sends an idle packet when nothing has been sent for two
seconds. That idle packet is the one packet the driver sends unasked,
and its cutout is not recorded, as the KLUG reports nothing for it.
The runner's own idle packets go through `send` like any other packet
and are recorded.

| Interface | KLUG |
| --------- | ---- |
| open | `RESET`, so a run that was killed has not left the mode on; `PING` for the version; `DCC_EIN` (answered `OK`); 2.2 s for the track to come up; then the keep-alive thread |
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
second in lockstep. At that pace the KLUG puts one of its own idle
packets between every two packets the driver sends, the copies of a
`repeat` burst included (seen on an oscilloscope). An idle is not a
packet to the decoder, so the two-copy rule for a write (RCN-214)
still holds, but "back to back" on the KLUG means with an idle
between. The runner fills a window with pairs of an idle packet and a
speed packet, and the KLUG adds its own idle after each, so on the
KLUG each cutout to the decoder takes four packets where it takes two
on other stations. A large window therefore takes about twice as
long: a 5,000-cutout window takes some three minutes.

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
packet, and the driver makes that the idle packet. An EX-CSB1 is run
through this protocol, with the bench firmware change described in
`docs/test-station-protocol.md`.

| Interface | Protocol |
| --------- | -------- |
| open | `HELLO 1`, sent once more if not answered in 1.5 s; `IDLE -`, so that the background packet is the idle packet |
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
   `test_station.py` (TCP) are the patterns.
   `open_controller(name, host, port, wire)` in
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
3. Send only what the runner asks for. The runner sends every packet
   to a decoder, the speed packets that fill a window included, so
   the driver must stop any loco refresh of the station's own and
   send nothing to a vehicle address of its own accord. Idle packets
   are allowed: a station that needs a packet to keep the track
   alive, or that has nothing queued, may send the idle packet.
4. Strip what the station adds. `packet` is the DCC packet as the
   scenario sent it, without the XOR byte and without preamble; the
   runner matches it byte for byte against what it sent.
5. Register the name in `drivers/__init__.py`, in `DRIVERS` and in
   `open_controller`, and add any options it needs to the runner's
   argument parser; keep them out of the core.
6. Test it offline against `tests/fake_controller.py` as a pattern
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
after every packet the runner sends, silent or not, the idle and
speed packets that fill a window included, because a late reply is
counted in cutouts to the address. Give the build a decoder profile
in `decoder-railcom.toml`,
name the firmware with `--firmware` so each build's results say which
it was, and use the exit status (`../verdicts.md`).
