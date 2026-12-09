"""A DCC test station that speaks the open test-station protocol.

The protocol is plain ASCII lines, Part 1 of
docs/test-station-protocol.md: HELLO,
SEND, PWR, IDLE, and one pushed `C` line for every cutout, silent ones
included, carrying the packet before the cutout and the raw channel
bytes. This driver uses push only; poll is optional in the protocol
and not needed here.

The station sends the bytes of SEND and IDLE as given, so this driver
appends the XOR byte to both lines. The runner and the scenarios hand
over packets without the XOR byte, as for every other driver.

The driver connects over TCP, the one transport it has been run on.
`host` is a TCP host name or address with `port`, or
`replay:<wire.log>` to play a recorded run back (drivers/replay.py).

Every line both ways goes to the wire log before it is parsed
(drivers/wire.py), so a run on a station we do not have can be
diagnosed from its run folder.

Everything protocol stays in this file: command words, the reply and
record formats, the 16-bit sequence number, BUSY and the SEND id.
"""

from __future__ import annotations

import socket
import sys
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Protocol

from decoder_railcom import clock
from decoder_railcom.clock import Clock, clock_of
from decoder_railcom.drivers.base import ControllerError, Cursor, Cutout, LinkLost
from decoder_railcom.drivers.wire import WireLog

VERSION = "1"
# How long a reply may take, beyond any wait the command itself asks
# for (PWR). The protocol puts a queued packet on the track within 1 s.
REPLY_S = 3.0
# HELLO is sent again once if the station does not answer in time.
HELLO_TRIES = 2
HELLO_WAIT_S = 1.5
# A station pushes a record for every cutout, its background packet's
# included, so none at all for this long means it is not pushing.
FIRST_RECORD_S = 3.0
# After ERR SEND BUSY the command goes again after the next record,
# for at most this long.
BUSY_S = 3.0
SEQ_MOD = 65536
# Written at the start of the wire log: every clock reading the
# runner takes and every mark and cutouts call then has a note, empty
# calls included, which a replay holds the run to (drivers/replay.py).
CALLS_NOTE = "driver test-station: every clock reading, mark and cutouts call is noted"
ID_MAX = 65535


class Link(Protocol):
    """A byte stream split into lines, so that tests can script one. A
    link that runs on a clock of its own (the replay) has a `clock`
    attribute, which the driver and the runner then use."""

    name: str

    def write(self, data: bytes) -> None: ...

    def read_line(self, timeout: float) -> bytes | None:
        """The next line without its line end, or None by the timeout.
        Raises OSError when the link has closed."""
        ...

    def close(self) -> None: ...


def _split(buffer: bytes) -> tuple[bytes | None, bytes]:
    """The first whole line in the buffer, without LF and one CR
    before it, and the rest."""
    if b"\n" not in buffer:
        return None, buffer
    line, rest = buffer.split(b"\n", 1)
    return line.removesuffix(b"\r"), rest


class TcpLink:
    def __init__(self, host: str, port: int) -> None:
        self.name = f"tcp {host}:{port}"
        self.sock = socket.create_connection((host, port), timeout=5)
        self.buffer = b""

    def write(self, data: bytes) -> None:
        self.sock.sendall(data)

    def read_line(self, timeout: float) -> bytes | None:
        end = time.monotonic() + timeout
        while True:
            line, self.buffer = _split(self.buffer)
            if line is not None:
                return line
            left = end - time.monotonic()
            if left <= 0:
                return None
            self.sock.settimeout(left)
            try:
                data = self.sock.recv(4096)
            except TimeoutError:
                return None
            if not data:
                raise OSError("station closed the connection")
            self.buffer += data

    def close(self) -> None:
        self.sock.close()


REPLAY = "replay:"


def open_link(host: str, port: int) -> Link:
    if host.startswith(REPLAY):
        from decoder_railcom.drivers.replay import ReplayLink

        return ReplayLink(host.removeprefix(REPLAY))
    return TcpLink(host, port)


def _hex_field(text: str) -> bytes:
    return b"" if text == "-" else bytes.fromhex(text)


def _xor(data: bytes) -> int:
    """The XOR of all the bytes: the DCC error detection byte."""
    x = 0
    for b in data:
        x ^= b
    return x


def _with_xor(packet: bytes) -> str:
    """A packet without its XOR byte as hex for a SEND or IDLE line,
    the XOR byte appended: the station adds nothing."""
    return (packet + bytes([_xor(packet)])).hex().upper()


def parse_record(line: str) -> tuple[int, Cutout]:
    """A `C` line as (seq, cutout), the XOR byte checked and removed.
    Raises ValueError with the reason for a line that does not parse."""
    f = line.split(" ")
    if len(f) < 7 or f[0] != "C":
        raise ValueError("a C record has at least 7 fields")
    seq = int(f[1])
    if not 0 <= seq < SEQ_MOD:
        raise ValueError(f"seq {seq} out of range")
    if f[2] != "-":
        int(f[2])
    packet = _hex_field(f[3])
    if len(packet) < 2:
        raise ValueError("packet shorter than an address and its XOR byte")
    xor = _xor(packet[:-1])
    if xor != packet[-1]:
        raise ValueError(f"XOR byte {packet[-1]:02X}, expected {xor:02X}")
    ch1, ch2 = _hex_field(f[4]), _hex_field(f[5])
    if any("=" not in kv for kv in f[7:]):
        raise ValueError("a field after the flags is not key=value")
    return seq, Cutout(packet[:-1], ch1, ch2, "F" in f[6])


def speed_packet(addr: int, speed: int) -> bytes:
    """128-step forward speed to a short or long address, without the
    XOR byte; the IDLE line appends it."""
    long = bytes([0xC0 | (addr >> 8), addr & 0xFF])
    head = bytes([addr]) if addr <= 127 else long
    return head + bytes([0x3F, 0x80 | speed])


class NotedClock:
    """The host's clock, with every reading noted in the wire log as
    `clock <us>` on the log's own scale, so that a replay can give the
    runner the same readings and so the same decisions."""

    def __init__(self, wire: WireLog) -> None:
        self.wire = wire

    def monotonic(self) -> float:
        t = clock.HOST.monotonic()
        self.wire.note(f"clock {self.wire.us_at(t)}")
        return t

    def sleep(self, seconds: float) -> None:
        clock.HOST.sleep(seconds)


class TestStation:
    __test__ = False  # a driver, not a pytest class

    def __init__(
        self,
        link: Link,
        drive: tuple[int, int] | None = (3, 20),
        wire: WireLog | None = None,
    ) -> None:
        self.link = link
        self.drive = drive
        self.wire = wire if wire is not None else WireLog(None)
        # The replay link's clock, or the host's with every reading
        # noted; and the replay's record of each call, or None.
        self.clock: Clock = getattr(link, "clock", None) or NotedClock(self.wire)
        self.anchor: Callable[[str], list[int] | None] | None = getattr(
            link, "anchor", None
        )
        self.cond = threading.Condition()
        self.replies: deque[str] = deque()
        self.records: deque[tuple[int, Cutout]] = deque()
        self.last_raw: int | None = None  # seq as the station sent it
        self.last: int = -1  # the same, counted on past 65535
        self.gaps = 0  # gaps in seq, each of one or more records
        self.lost_records = 0  # records missing in those gaps, or unparsed
        self.fault: str | None = None  # the link has failed
        self.next_id = 1
        self.closing = False
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()
        self.wire.note(f"link {link.name}")
        self.wire.note(CALLS_NOTE)
        self.hello = self._hello(HELLO_TRIES)
        self.info = dict(kv.split("=", 1) for kv in self.hello.split()[3:] if "=" in kv)
        self._background()

    # -- the reader thread --

    def _read(self) -> None:
        while not self.closing:
            try:
                raw = self.link.read_line(0.1)
            except OSError as e:
                with self.cond:
                    self.fault = f"link failed: {e}"
                    self.cond.notify_all()
                self.wire.note(self.fault)
                return
            if raw is None:
                continue
            self.wire.received(raw)
            line = raw.decode("ascii", errors="replace")
            if line.startswith("C "):
                self._record(line)
            elif line.startswith(("OK", "ERR")):
                with self.cond:
                    self.replies.append(line)
                    self.cond.notify_all()
            elif line.strip() and not line.startswith("X "):
                self.wire.note("unexpected line from the station")

    def _record(self, line: str) -> None:
        try:
            seq, cutout = parse_record(line)
        except ValueError as e:
            # The cutout is lost to the runner, as in a gap; the record
            # itself is in the wire log for the diagnosis.
            with self.cond:
                self.lost_records += 1
            self._warn(f"bad C record ({e}): {line}")
            return
        with self.cond:
            if self.last_raw is not None and seq != (self.last_raw + 1) % SEQ_MOD:
                self.gaps += 1
                self.lost_records += (seq - self.last_raw - 1) % SEQ_MOD
                self._warn(f"seq gap: {self.last_raw} then {seq}")
            step = 0 if self.last_raw is None else (seq - self.last_raw) % SEQ_MOD
            self.last = seq if self.last_raw is None else self.last + step
            self.last_raw = seq
            self.records.append((self.last, cutout))
            self.cond.notify_all()

    def _warn(self, text: str) -> None:
        self.wire.note(text)
        print(f"test-station: {text}", file=sys.stderr)

    # -- commands --

    def _fail(self, text: str) -> ControllerError:
        self.wire.note(f"error: {text}")
        return ControllerError(text)

    def _gone(self, text: str) -> LinkLost:
        self.wire.note(f"error: {text}")
        return LinkLost(text)

    def _write(self, line: str) -> None:
        data = line.encode("ascii")
        self.wire.sent(data)
        try:
            self.link.write(data + b"\r\n")
        except OSError as e:
            raise self._gone(f"link failed: {e}") from e

    def _reply(self, word: str, wait: float) -> str:
        """The next reply, which must be to `word`. A second answer to
        a HELLO that was sent twice is dropped."""
        end = time.monotonic() + wait
        with self.cond:
            while True:
                while not self.replies:
                    if self.fault is not None:
                        raise self._gone(self.fault)
                    left = end - time.monotonic()
                    if left <= 0:
                        raise self._fail(f"no reply to {word} within {wait:.1f} s")
                    self.cond.wait(left)
                reply = self.replies.popleft()
                if word == "HELLO" or not reply.startswith("OK HELLO "):
                    break
                self.wire.note("a late answer to HELLO, dropped")
        parts = reply.split()
        if len(parts) < 2 or parts[1] != word:
            raise self._fail(f"reply {reply!r} is not to {word}")
        return reply

    def _command(self, line: str, wait: float = REPLY_S) -> str:
        self._write(line)
        reply = self._reply(line.split()[0], wait)
        if reply.startswith("ERR"):
            raise self._fail(f"station refused {line!r}: {reply}")
        return reply

    def _hello(self, tries: int) -> str:
        for _ in range(tries):
            self._write(f"HELLO {VERSION}")
            try:
                reply = self._reply("HELLO", HELLO_WAIT_S)
            except ControllerError:
                if self.fault is not None:
                    raise
                continue
            parts = reply.split()
            if parts[0] != "OK" or len(parts) < 3 or parts[2] != VERSION:
                raise self._fail(f"station does not speak version {VERSION}: {reply}")
            return reply
        raise self._fail(f"no answer to HELLO after {tries} tries")

    def _background(self) -> None:
        if self.drive is None:
            self._command("IDLE -")
        else:
            packet = speed_packet(*self.drive)
            self._command(f"IDLE {_with_xor(packet)}")

    # -- the Controller interface --

    def describe(self) -> dict[str, str]:
        return {
            "driver": "test-station",
            "transport": self.link.name,
            "build": self.hello,
            "name": self.info.get("name", ""),
            "fw": self.info.get("fw", ""),
            "caps": self.info.get("caps", ""),
        }

    def send(self, packet: bytes, repeat: int) -> None:
        if not 1 <= repeat <= 255:
            raise self._fail(f"repeat {repeat} is outside 1 to 255")
        sid = self.next_id
        self.next_id = sid % ID_MAX + 1
        # `packet` comes without its XOR byte, as for every driver.
        line = f"SEND {sid} {repeat} {_with_xor(packet)}"
        clock = clock_of(self)
        end = clock.monotonic() + BUSY_S
        while True:
            self._write(line)
            reply = self._reply("SEND", REPLY_S)
            parts = reply.split()
            if len(parts) < 3 or parts[2] != str(sid):
                raise self._fail(f"reply {reply!r} is not to SEND {sid}")
            if reply.startswith("OK"):
                return
            if not reply.endswith(" BUSY"):
                raise self._fail(f"station refused {line!r}: {reply}")
            if clock.monotonic() >= end:
                raise self._fail(
                    f"the station's queue stayed full for {BUSY_S:.0f} s: "
                    f"{line!r} was answered BUSY each time"
                )
            with self.cond:
                seen = self.last

            def moved(seen: int = seen) -> bool:
                return self.last != seen

            self._await(moved, end)

    def _await(self, done: Callable[[], bool], end: float) -> bool:
        """Wait on the driver's clock until `done` holds or the time
        `end`; False on the time. Polls, so that a replay's clock moves
        on while the driver waits."""
        clock = clock_of(self)
        while True:
            with self.cond:
                if done():
                    return True
                if self.fault is not None:
                    raise self._gone(self.fault)
            if clock.monotonic() >= end:
                return False
            clock.sleep(0.005)

    def lost(self) -> int:
        with self.cond:
            return self.lost_records

    def _recorded(self, kind: str) -> list[int] | None:
        """In a replay, the numbers the recording noted for this call,
        at whose time the replay now is; None on a station."""
        if self.anchor is None:
            return None
        try:
            return self.anchor(kind)
        except OSError as e:
            raise self._gone(str(e)) from e

    def mark(self) -> Cursor:
        end = clock_of(self).monotonic() + FIRST_RECORD_S
        if not self._await(lambda: self.last_raw is not None, end):
            raise self._fail("the station pushed no C records")
        # In the order the notes were written: the clock readings above,
        # then the mark.
        recorded = self._recorded("mark")
        with self.cond:
            cursor = self.last + 1
        if recorded is not None:
            # The recording's reader may not yet have taken in a record
            # whose line had arrived; the replay's has. Records from the
            # recorded cursor on are still held, so it is taken.
            if cursor < recorded[0]:
                raise self._gone(f"replay: mark {cursor}, recording has {recorded[0]}")
            cursor = recorded[0]
        self.wire.note(f"mark {cursor}")
        return cursor

    def cutouts(self, since: Cursor) -> tuple[list[Cutout], Cursor]:
        recorded = self._recorded("cutouts")
        # A replay hands back exactly the records the recorded call did.
        limit = None if recorded is None else recorded[2]
        with self.cond:
            if self.fault is not None:
                raise self._gone(self.fault)
            while self.records and self.records[0][0] < since:
                self.records.popleft()
            got = []
            while self.records and (limit is None or self.records[0][0] < limit):
                got.append(self.records.popleft())
        cursor = got[-1][0] + 1 if got else since
        self.wire.note(f"cutouts from {since}: {len(got)}, next {cursor}")
        if recorded is not None and recorded != [since, len(got), cursor]:
            raise self._gone(
                f"replay: cutouts from {since}: {len(got)}, next {cursor};"
                f" recording has from {recorded[0]}: {recorded[1]},"
                f" next {recorded[2]}"
            )
        return [c for _, c in got], cursor

    def power_cut(self, seconds: float) -> None:
        ms = max(1, min(60000, round(seconds * 1000)))
        self._command(f"PWR {ms}", REPLY_S + ms / 1000)

    def close(self) -> None:
        try:
            if self.fault is None:
                self._command("IDLE -")
        except ControllerError:
            pass
        finally:
            self.closing = True
            self.reader.join(timeout=1.0)
            self.link.close()
            self.wire.note(
                f"closed; seq gaps {self.gaps}, records lost {self.lost_records}"
            )
