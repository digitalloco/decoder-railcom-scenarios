# A Simple Open Protocol for DCC Test Stations

Draft 0.9, 2026-12-09. For discussion; every part of it is open to
change. Working name: DCC Test Station Protocol (DTSP), also open.
Comments from station builders are welcome as issues on this
repository.

The document is in two parts. Part 1 is what a station needs today
to run every scenario in this repository: level 1 of the protocol,
over TCP. It has been built on one station and run against a real
decoder, and it is firm enough to build to. Part 2 is for
discussion: other transports, optional capabilities and later
levels. Nothing in Part 2 is needed today, none of it has been built,
and any of it may change.

## Purpose

A DCC test station puts chosen DCC packets on a test track and reports
what each decoder sends back by RailCom. Programs that test decoders,
such as the scenarios in this repository, need such a station. Today
each station has its own interface, so each test program needs a
driver for each station.

This document proposes one plain text protocol that any test station
can offer and any test program can use. The aim is a protocol simple
enough for a Raspberry Pi Pico with an H-bridge to implement in an
afternoon, with room for a full test station to report much more. The
protocol is designed from what a test program needs. It is not derived
from any maker's protocol.

## The approach in one page

The test program and the station exchange plain ASCII lines over a
TCP connection. The station reports the RailCom bytes exactly as
received, still 4-of-8 encoded, and the test program decodes them, so
the station needs no knowledge of RailCom messages. The station also
reports every cutout, silent ones included, because many tests depend
on a decoder not answering.

What a station needs today is four commands and one report. The test
program sends the commands below, and the station answers each with
`OK` or `ERR`.

| Test program to station | Meaning |
| ----------------------- | ------- |
| `HELLO 1` | Agree the version; the answer says what the station can do |
| `SEND <id> <count> <bytes>` | Send packet and XOR byte `count` times, back to back |
| `PWR <ms>` | Track power off for a time, then on |
| `IDLE <bytes>` | Packet and XOR byte sent when nothing is queued; default FF 00 FF |

The station sends one line of its own for every cutout, `C <seq> <id>
<packet> <ch1> <ch2> <flags>`: the packet before the cutout and the
bytes heard in each channel. Everything else is optional and in Part
2: a station lists what it has in its hello reply, and a station with
none of it is complete for today's scenarios. Timing measurements and
bit-level tests come later, and where a station already has them, the
protocol will follow the station's form.

## Design rules

The rules below shaped every choice in the rest of the document.

1. **A small mandatory base.** A station must offer only hello, send,
   power off, the background packet and the cutout reports. Everything
   else is optional, and a station says in its hello reply which
   optional parts it has.
2. **Raw data, no interpretation.** The station reports the RailCom
   bytes exactly as received, still 4-of-8 encoded. The test program
   decodes them. A station therefore needs no knowledge of RailCom
   message types, and a decoding error cannot hide inside the station.
3. **Every cutout is reported, silent ones included.** A test often
   depends on a decoder not answering, and silence can only be seen if
   every cutout is reported.
4. **Human readable.** ASCII lines that a person can type in a
   terminal and read in a log.

## What crosses the interface

The host is the test program; the station is the hardware that drives
the track. The last column says whether a station needs the item
today (Part 1) or whether it is for discussion (Part 2).

| Host to station | Why | Part |
| --------------- | --- | ---- |
| Hello, with protocol version | Agree a version; learn what it can do | 1 |
| Send a packet a number of times | The stimulus for every test | 1 |
| Power off for a time | Tests of power-up behaviour and stored state | 1 |
| Set the background packet | Keep a loco addressed, or not | 1 |
| Bit-level and timing control | Edge-of-standard tests | 2 |

| Station to host | Why | Part |
| --------------- | --- | ---- |
| Who it is and what it can do | Recorded with every test result | 1 |
| Each command accepted or refused | The host must know it went out | 1 |
| A record of every cutout | The response the tests judge | 1 |
| Timing per cutout | When a reply was sent, not just what | 2 |
| RailCom outside a cutout | Catches a late decoder | 2 |

A cutout record carries the packet that came before the cutout, the
channel 1 bytes, the channel 2 bytes, and flags for errors seen while
receiving. The packet is needed because a RailCom reply belongs to the
packet before the cutout in which it is sent.

Service mode on a programming track is not covered. It answers by
current pulses rather than RailCom, and is left to a later version.

## Part 1: what a station needs today

Part 1 is level 1 of the protocol. Level 1 is enough for the
scenarios of this repository as they stand, because they judge which
bytes a decoder sends in which cutouts and never the time at which it
sends them. Its form has been checked against what the scenarios do,
command by command, and one station has been built to it (a DCC-EX
EX-CSB1 with a bench firmware change) and run against a real decoder
with every scenario.

### Transport

The station listens for TCP connections and accepts one at a time; a
second is refused while the first is open. Each new connection starts
in the default state described under `HELLO`. The port is 2561, one
above the DCC-EX port 2560, so that a DCC-EX station can offer both.

### Lines

Every message is one line of printable ASCII. A station ends each line
it sends with CR LF, which displays correctly on any terminal. From
the host a station accepts CR, LF or CR LF: either character ends a
line, and an empty line is ignored. A person can therefore type
commands from a terminal that sends CR alone, such as a VT100. The
station does not echo what it receives. A line is at most 255
characters before the line end. Fields are separated by single spaces.
Command words and keys are upper case.

Byte strings are written in upper-case hex, two digits a byte, with no
spaces between bytes: `033F80BC` is the four bytes 03, 3F, 80 and BC. An
empty byte string is written `-`.

Numbers are decimal unless the field is a byte string.

There are three kinds of line:

| Kind | Sent by | Starts with |
| ---- | ------- | ----------- |
| Command | Host | A command word: `HELLO`, `SEND`, ... |
| Reply | Station | `OK` or `ERR` |
| Report | Station | A one-letter type: `C` |

Every command gets exactly one reply, and replies come in the order of
the commands. Reports may come at any time between replies. A host
must therefore read every line and sort it by its first word.

### HELLO

```text
HELLO <version>
```

The host sends the highest protocol version it speaks; this document
is version 1. The station answers with the version it will use, and
key=value pairs describing itself:

```text
OK HELLO 1 name=PicoTest fw=0.3 caps= maxlen=16 queue=8
```

| Key | Meaning |
| --- | ------- |
| `name` | Station name, no spaces |
| `fw` | Firmware version, no spaces |
| `caps` | Comma-separated optional capabilities (Part 2); empty for none |
| `maxlen` | Longest packet accepted, in bytes with the XOR byte |
| `queue` | How many `SEND` commands the station can hold |

`maxlen` must be at least 13: the longest packet in the current
scenarios (a DCC-A block read) has 12 bytes, plus the XOR byte. The
recommended value is 16, since the scenario format allows 15 bytes
before the XOR byte. `queue` may be 1. `HELLO` also empties the
send queue and restores the default background packet. It does not
reset the cutout sequence number, which simply keeps counting. A
station may add other keys; a host ignores keys it does not know.

`HELLO` also switches the track power on, with the RailCom cutout, if
it is off. The protocol has no other command for it, so a station
that starts with the track off must do this. The host expects packets
on the track and cutout records from the `OK HELLO` on.

### SEND

```text
SEND <id> <count> <bytes>
```

`id` is a number chosen by the host, from 1 to 65535, which comes back
in the reply. `count` is the number of copies, 1 to 255. `bytes` is
the whole packet as it goes on the track, XOR byte last. The station
sends the bytes as given and adds nothing. A test can therefore send a
wrong XOR byte, or bytes after the XOR byte, on a station able to
send them.

A station that cannot send a wrong XOR byte checks the bytes: if the
XOR of all of them is not 0, the station answers
`ERR SEND <id> BADXOR` and puts nothing on the track, none of the
copies.

The station queues the command and replies at once. `OK SEND` means
only that the command is queued, not that the packet is on the track;
the cutout records show when it went out. A station with a full queue
answers `ERR SEND <id> BUSY`, and the host sends the command again
after the next cutout record.

```text
OK SEND 17
ERR SEND 18 TOOLONG
```

The copies go out back to back: no other packet goes on the track
between the first copy and the last. A host uses a count above 1
where packets may follow one another directly, as RCN-218 1.2 allows
for DCC-A messages. Where a gap is wanted between two copies (RCN-211
6 obliges a decoder to act on packets to its address only when they
are at least 5 ms apart), the host sends one copy per `SEND` with an
idle packet in a `SEND` of its own between. Each copy has a full preamble
and is followed by a cutout. Commands are sent in the order received,
and a command already in the queue when the one before it finishes
follows it at once. A station puts a queued packet on the track within
one second of its `OK SEND`; the host gives up on a packet that has
not appeared after three seconds. When the queue is empty the station
sends the background packet (see `IDLE`).

### PWR

```text
PWR <ms>
```

The station switches track power off, waits `ms` milliseconds, and
switches it on again. RailCom stays enabled. The reply comes once the
power is back on:

```text
OK PWR
```

`ms` is from 1 to 60000, and a station must accept at least 4000.
Queued `SEND` commands wait until the power is back on, and the first
of them is the first packet on the track after power returns, ahead of
any packet of the station's own; a host that queues a packet before
`PWR` thus knows which packet a decoder sees first after power-up. No
cutouts are reported while the power is off.

### IDLE

```text
IDLE <bytes>
IDLE -
```

`IDLE` sets the background packet: the packet that the station sends
whenever its queue is empty. `bytes` follows the rule of `SEND`: the
whole packet, XOR byte last, sent as given. A station that cannot send
a wrong XOR byte answers `ERR IDLE BADXOR` and keeps the background
packet it had. The default, after `HELLO` and at power-up, is the DCC
idle packet FF 00 (XOR byte FF), and `IDLE -` restores it. The reply
is `OK IDLE`.

A test program can use `IDLE` with a packet to keep a loco addressed
between test packets, for example with its speed packet. The driver
in this repository does not: it sends `IDLE -`, so that the
background packet is the idle packet, and sends every packet to a
decoder itself with `SEND`, the speed packets that keep a decoder
addressed included (`reference/scenario-format.md`, "How a window is
judged"). The decoder then sees the same packets on every station,
and the wire log holds every one of them. Any background packet
also stops a decoder from dropping out of digital mode while the
test program is busy.

The background packet is the only packet of the station's own: any
loco refresh of its own stops while the protocol is in use, so the
host always knows what is on the track. A test can therefore leave a
decoder unaddressed for a set time, with `IDLE -` and a wait, which
some RCN-217 and RCN-218 rules need (for example what a decoder does
after more than five seconds without a packet to its address).

### The cutout record

The station sends one `C` line for every cutout as soon as the cutout
ends, for the background packet as well as for the host's packets.
The background packet's cutouts are needed because a test that sets
a packet to a decoder's address as the background counts a late
reply in cutouts after any packet to that address, and because a
silent cutout after an idle packet shows that the track was running.
A host also learns from them when its queue ran empty.

```text
C <seq> <id> <packet> <ch1> <ch2> <flags>
```

| Field | Content |
| ----- | ------- |
| `seq` | Cutout number, plus 1 for every cutout |
| `id` | `-`, or the `SEND` id of the packet before the cutout (Part 2) |
| `packet` | That packet as it went on the track, XOR byte included |
| `ch1` | Bytes received in channel 1, still 4-of-8 encoded, or `-` |
| `ch2` | Bytes received in channel 2, still 4-of-8 encoded, or `-` |
| `flags` | `.` for none, or `F` for a framing error (a bad stop bit) |

`seq` counts from 0 to 65535 and then starts again at 0. It is not
reset by `HELLO`, so a host takes its starting point from the first
record it sees. A gap in `seq` means a record was lost; the host
treats every test that spans the gap as an error, since the lost
record may be the one that test depended on.

The track signal comes first. If the link cannot take records as fast
as the cutouts come, the station drops records; it never delays or
changes the track signal to wait for the link. The dropped records
still use their sequence numbers, so the host sees the loss as a gap
in `seq`.

A station at level 1 may give `-` as the id in every record. The host
then finds its own packet in the records by its bytes, which is how
the tools in this repository work: they never use the id. A station
may add `key=value` fields after the flags (Part 2); a host ignores
keys it does not know.

### Errors

```text
ERR <command> [<id>] <code>
```

| Code | Meaning |
| ---- | ------- |
| `SYNTAX` | The line could not be parsed |
| `UNKNOWN` | No such command |
| `TOOLONG` | The packet is longer than `maxlen` |
| `BADXOR` | The XOR of the bytes is not 0; nothing was sent |
| `BUSY` | The queue is full; try again after the next cutout record |

### Time limits

The host waits a fixed time for each answer. The times below are
those of the driver in this repository.

| The host waits for | At most |
| ------------------ | ------- |
| The reply to `HELLO` | 1.5 s |
| The reply to `SEND` or `IDLE` | 3 s |
| The reply to `PWR <ms>` | `ms` plus 3 s |
| The first `C` record after `OK HELLO` | 3 s |
| Its own packet in the records, after `OK SEND` | 3 s |

A host that gets no reply to `HELLO` sends `HELLO` once more, so a
station may see two in a row and answers both. After any other limit
the host stops the run with an error.

### An example session

A station at level 1 with no optional capability. The host reads a
decoder's CV 1 by POM at address 3. After the second copy the decoder
answers: `A3AC` in channel 1 is ID 1 with the high part of the
address, 0, and `ACA5` in channel 2 is ID 0 with the value 3. The
sequence numbers continue from before the `HELLO`.

```text
> HELLO 1
< OK HELLO 1 name=PicoTest fw=0.3 caps= maxlen=16 queue=8
< C 812 - FF00FF - - .
< C 813 - FF00FF - - .
> SEND 1 2 03E40000E7
< OK SEND 1
< C 814 - 03E40000E7 - - .
< C 815 - 03E40000E7 A3AC ACA5 .
< C 816 - FF00FF - - .
> PWR 500
< OK PWR
< C 817 - FF00FF - - .
```

## Part 2: for discussion

Nothing below is needed to run today's scenarios, none of it has been
built on a station, and all of it is open. It is here so that station
builders can say what their stations already do and what they would
need.

### Levels

The protocol is planned in three levels. Each level adds to the one
before and changes nothing in it, so a station can start at the first
level and grow.

| Level | What a test program can then do | Status |
| ----- | -------------------------------- | ------ |
| 1. Minimum | Run every current scenario (Part 1) | Built and run |
| 2. Timing | Check when each reply was sent | Likely |
| 3. Extended | Bit-level faults, edge-of-standard timing | Not drafted |

Level 2 is the timing keys and the `X` report below; level 3 is
bit-level commands, timing faults, voltage and the like. Byte-level
faults, such as a wrong XOR byte, need no level 3: a station that
sends the bytes of `SEND` as given can send them at level 1.

Level 2 adds measurements that test stations already make; the meaning
is likely to stay, though names and units may change. Level 3 is a
menu, not a single step, and this draft deliberately does not define
it: a station that already generates bit streams or sets bit timing
should propose its own form, and the protocol will follow what works
on a real station.

### Other transports

The protocol needs only a stream of characters in each direction, and
it is 7-bit printable ASCII, so no transport needs escaping or framing
of its own. It could therefore run unchanged over the transports
below as well as TCP. Only TCP has been built and run; the tools in
this repository speak TCP only.

| Transport | Settings |
| --- | --- |
| UART | 115200 baud, 8N1, no flow control, unless documented |
| USB serial (CDC) | None; the baud rate setting is ignored |
| WebSocket | Text frames; one connection at a time |

A WebSocket carries messages, not a stream, so one rule would be added
for it: the receiver joins the text frames into one stream of
characters and splits that stream at the line ends as usual. A sender
may then put one line in a frame, several lines, or part of a line,
and a host written for TCP needs no other change.

Opening a USB serial port resets some stations, so a host on USB would
wait until the station answers `HELLO` before it sends anything else.

At 115200 baud a `C` line of 40 characters takes about 3.6 ms to send
with its line end. The shortest packet with its cutout, a three-byte
idle packet, takes about 5 ms on the track, and a longer packet gives
a longer line but also more time, so push would keep up on a UART at
level 1. With the timing keys of level 2 the line is longer, and a
station on a UART may need a higher rate.

### Capabilities

A station lists the optional parts it has in the `caps` key of its
hello reply. The names proposed so far:

| Capability | What it adds |
| ---------- | ------------ |
| `ID` | The `SEND` id in each `C` record |
| `POLL` | Records kept in a ring and read on request |
| `TIMING` | Timing keys on each `C` record |
| `CLOCK` | The station clock on each record and in the `PWR` reply |
| `OUTSIDE` | The `X` report of RailCom bytes outside a cutout |

### The send id (`ID`)

A station with the capability `ID` gives, in each `C` record, the
`SEND` id of the packet before the cutout when that packet was sent by
the host, and `-` for the background packet. Carrying the id through
the station's packet queue to the cutout is the hardest part of the
record for some stations, which is why it is optional; a host can
always find its packet by its bytes instead.

### Timing keys (level 2)

A station with the matching capability adds these keys to the record:

| Key | Meaning | Capability |
| --- | ------- | ---------- |
| `cs`, `ce` | Cutout start and end, after the end bit | `TIMING` |
| `s1`, `e1` | Channel 1 first start, last stop, after `cs` | `TIMING` |
| `s2`, `e2` | The same for channel 2 | `TIMING` |
| `pre` | Preamble bits sent before the packet | `TIMING` |
| `t` | Station clock at cutout start, wraps at 2^32 | `CLOCK` |

Every time is in microseconds. The keys `s1` to `e2`
let a test check that a decoder starts and ends each channel inside
its RCN-217 window. The keys `cs`, `ce` and `pre` show what the
station itself put on the track, so that a fault in the station is
not taken for a fault in the decoder. The key `t` dates every cutout
on one clock, so that time limits such as the 0.5 s answer to a POM
read can be judged from the station's records and not from when the
host happened to read them.

A station with the capability `CLOCK` also adds `off=<t>` and
`on=<t>` to the `PWR` reply, the station clock at the moments power
went off and came back, so that a test can see the true off time and
how long the track took to come up.

### RailCom outside a cutout (`OUTSIDE`)

A station with the capability `OUTSIDE` also reports RailCom bytes
heard outside a cutout, which catches a decoder that answers late:

```text
X <seq> <bytes> <us>
```

`seq` is the cutout before the bytes, and `us` the time from the end
of that cutout to the first start bit.

### Poll (`POLL`)

Push is the simplest for a small station. A station may also offer
poll, which lets a busy station buffer and lets a slow host catch up;
the host chooses between them.

The station keeps cutout records in a ring buffer. The host switches
push off, and then asks for every record from a sequence number on:

```text
PUSH OFF
CUTS <from>
```

The reply to `PUSH OFF` is `OK PUSH`. `PUSH ON` switches push back on,
and `HELLO` does the same. Records go into the ring whether push is on
or off.

The station answers with the `C` lines it holds from that number on,
oldest first, then a reply giving the next number to ask for and the
oldest number still held:

```text
C 4711 - 033F80BC A55A - .
C 4712 - 033F80BC - - .
OK CUTS next=4713 oldest=4200
```

Before sending a test packet, the host needs to know where the next
cutout will start in the ring. `SEQ` asks for that:

```text
SEQ
OK SEQ next=4713
```

If `from` is older than `oldest`, records have been lost; the reply is
then `ERR CUTS LOST oldest=<n>`, and the host treats the test as
failed. A station may cap the number of lines in one answer; the host
keeps asking from `next`.

### Open questions

1. Push, poll or both at level 1. This draft makes push mandatory and
   poll optional; station builders are asked which fits their station.
2. Whether level 2 needs the time of each RailCom byte, not just the
   first start bit and last stop bit of each channel.
3. Timing resolution: whole microseconds, or tenths for some
   edge-of-standard tests.
4. Which bit-level tests stations already have, and in what form, as
   the starting point for level 3.
5. Name of the protocol.
6. Whether the division of work is right: the station reports raw
   bytes and the test program decodes them.
7. Whether anything is missing from the mandatory core, or is in it
   and should not be.
8. Which transports besides TCP are worth defining.

## In this repository

The `test-station` driver
(`src/decoder_railcom/drivers/test_station.py`, described in
`reference/controllers.md`) is a host for Part 1 over TCP, with push.
The quick start takes it with `--station` (`running.md`).
`tests/fake_station.py` is a station in software at level 1, which the
tests drive over the driver's link interface and over TCP. It is a
test aid and does not follow every rule of Part 1. Every run writes
`wire.log`,
each line to and from the station (`reference/output-formats.md`), so
a run on a station that is not to hand can be read line by line and
played back exactly.
