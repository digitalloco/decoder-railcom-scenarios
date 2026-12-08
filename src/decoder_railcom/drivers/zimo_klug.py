"""ZIMO KLUG over USB serial, in its DCC_EIN mode.

The KLUG is ZIMO's USB loading tool. In DCC_EIN mode it takes raw DCC
packets as text (`senddcc`) and returns the RailCom bytes it heard
(`sendbidi`). It reports a cutout only when something was heard, so
the driver sends one packet at a time and waits for its line: a
packet with no line within the wait had a silent cutout. The
command and line formats follow ZIMO's published DCC_EIN protocol,
https://github.com/ZIMO-Elektronik/ULF_DCC_EIN (MPL-2.0); no code
from it is used here. The timing constants come from bench
measurements on one KLUG with firmware v0.3.6.

Everything KLUG stays in this file: the mode commands, the line
formats, the lockstep wait, the keep-alive, the power sequence.
"""

from __future__ import annotations

import contextlib
import os
import select
import sys
import threading
import time
from typing import Protocol

try:
    import serial  # pyserial: Linux, macOS and Windows

    HAVE_PYSERIAL = True
except ImportError:  # the termios port below then serves on POSIX
    HAVE_PYSERIAL = False

from decoder_railcom.dcc import address_of
from decoder_railcom.drivers.base import ControllerError, Cursor, Cutout

# A sendbidi line follows its own senddcc within 10 to 18 ms on the
# bench; nothing came later than that in 318 paired lines.
LINE_WAIT_S = 0.04
# The mode ends after 5 to 10 s without a senddcc, so something is
# sent at least this often while nothing else is going on.
KEEP_ALIVE_S = 2.0
# The track comes up about 2.1 s after DCC_EIN.
TRACK_UP_S = 2.2
# DCC_MAX_PACKET_SIZE in ZIMO's DCC library, XOR byte included.
MAX_PACKET = 18
IDLE = bytes([0xFF, 0x00])
# What each KLUG command does, for an error message.
DOES = {"RESET": " (track off)", "DCC_EIN": " (track on)", "PING": " (its build)"}


class Transport(Protocol):
    """A line-oriented serial port, so that tests can script one."""

    def write(self, text: str) -> None: ...

    def read_line(self, timeout: float) -> str | None:
        """The next line without its carriage return, or None by the
        timeout."""
        ...

    def close(self) -> None: ...


class PySerial:
    """The KLUG's USB CDC port through pyserial, which works the same
    on Linux, macOS and Windows. The settings are ignored by the
    device but set for the OS."""

    def __init__(self, path: str) -> None:
        assert HAVE_PYSERIAL
        self.port = serial.Serial(path, 115200, timeout=0.005)
        self.port.reset_input_buffer()
        self.buffer = b""

    def write(self, text: str) -> None:
        self.port.write((text + "\r").encode())

    def read_line(self, timeout: float) -> str | None:
        end = time.monotonic() + timeout
        while b"\r" not in self.buffer:
            if time.monotonic() >= end:
                return None
            # The read returns at the 5 ms timeout or with what is there.
            self.buffer += self.port.read(max(1, self.port.in_waiting))
        line, self.buffer = self.buffer.split(b"\r", 1)
        return line.decode(errors="replace").strip()

    def close(self) -> None:
        self.port.close()


class Serial:
    """The KLUG's USB CDC port through termios, for a POSIX system
    without pyserial; the settings are ignored by the device but set
    for the OS."""

    def __init__(self, path: str) -> None:
        import termios

        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        attrs = termios.tcgetattr(self.fd)
        attrs[0] = attrs[1] = attrs[3] = 0  # raw: no input, output or local flags
        attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        attrs[4] = attrs[5] = termios.B115200
        termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
        termios.tcflush(self.fd, termios.TCIOFLUSH)
        self.buffer = b""

    def write(self, text: str) -> None:
        os.write(self.fd, (text + "\r").encode())

    def read_line(self, timeout: float) -> str | None:
        end = time.monotonic() + timeout
        while b"\r" not in self.buffer:
            left = end - time.monotonic()
            if left <= 0:
                return None
            ready, _, _ = select.select([self.fd], [], [], min(left, 0.005))
            if ready:
                with contextlib.suppress(BlockingIOError):
                    self.buffer += os.read(self.fd, 4096)
        line, self.buffer = self.buffer.split(b"\r", 1)
        return line.decode(errors="replace").strip()

    def close(self) -> None:
        os.close(self.fd)


def open_transport(path: str) -> Transport:
    """pyserial when it is installed, else the termios port."""
    if HAVE_PYSERIAL:
        return PySerial(path)
    return Serial(path)


def _xor(packet: bytes) -> int:
    x = 0
    for b in packet:
        x ^= b
    return x


def _address_matches(field: str, packet: bytes) -> bool:
    """Whether a sendbidi line's address field, a type letter and four
    hex digits, is the address of `packet`. The letters are ZIMO's: b
    broadcast, s short loco, a and x accessory, l long loco, e
    automatic logon (address 254), i idle, t data transfer (253), u
    unknown or service. A line for another address is a late line
    for an earlier packet, not this packet's reply."""
    if len(field) != 5:
        return False
    letter, digits = field[0], field[1:]
    try:
        number = int(digits, 16)
    except ValueError:
        return False
    # The packet's first byte says the kind of address (RCN-211 3);
    # address_of gives the 14-bit number of a long address, which can
    # look like an accessory address, so the kind is read first.
    first = packet[0] if packet else 255
    if letter == "u":
        return True  # the KLUG could not type the packet; accept it
    if first == 0:
        return letter == "b"
    if 1 <= first <= 127:
        return letter == "s" and number == first
    if 128 <= first <= 191:
        return letter in "ax"
    if 192 <= first <= 231:
        return letter == "l" and number == address_of(packet)
    return letter in "tei"


def _channel(fields: list[str]) -> bytes:
    """The bytes of one channel from the sendbidi hex fields: a 4-of-8
    code byte is never 0x00, so 00 is the filler for nothing heard."""
    return bytes(v for v in (int(f, 16) for f in fields) if v != 0)


class ZimoKlug:
    def __init__(
        self,
        path: str,
        drive: tuple[int, int] | None = (3, 20),
        transport: Transport | None = None,
    ) -> None:
        self.path, self.drive = path, drive
        self.port: Transport = (
            transport if transport is not None else open_transport(path)
        )
        self.stream: list[Cutout] = []
        self.late_lines = 0  # sendbidi lines for an earlier packet, skipped
        self.lock = threading.Lock()
        self._stop = threading.Event()
        self._last_send = time.monotonic()
        # A RESET first: a run that was killed may have left the mode
        # on, and the KLUG then answers nothing else until it ends.
        self._ask("RESET")
        self.build = self._ask("PING")
        self._track_on()
        self._filler = threading.Thread(target=self._fill, daemon=True)
        self._filler.start()

    # -- the serial conversation --

    def _ask(self, command: str, wait: float = 0.5) -> str:
        self.port.write(command)
        deadline = time.monotonic() + wait
        while (left := deadline - time.monotonic()) > 0:
            line = self.port.read_line(left)
            if line is None:
                break
            if line.startswith(("sendbidi", "senddcc")):
                continue  # traffic from before; not the answer
            return line
        what = DOES.get(command, "")
        raise ControllerError(
            f"the KLUG gave no answer to {command}{what} within {wait} s"
        )

    def _track_on(self) -> None:
        reply = self._ask("DCC_EIN")
        if reply != "OK":
            raise ControllerError(
                f"cannot switch the track on: the KLUG answered {reply!r} "
                "to DCC_EIN, not OK"
            )
        time.sleep(TRACK_UP_S)
        self._last_send = time.monotonic()

    def _lockstep(self, packet: bytes) -> Cutout:
        """Send one packet and wait for its sendbidi line; no line
        within the wait is a silent cutout."""
        hexs = " ".join(f"{b:02x}" for b in packet + bytes([_xor(packet)]))
        self.port.write(f"senddcc {hexs}")
        self._last_send = time.monotonic()
        deadline = self._last_send + LINE_WAIT_S
        while (left := deadline - time.monotonic()) > 0:
            line = self.port.read_line(left)
            if line is None:
                break
            if line.startswith("sendbidi "):
                fields = line.split()
                if len(fields) != 10:
                    print(f"KLUG: odd line {line!r}", file=sys.stderr)
                    continue
                if not _address_matches(fields[1], packet):
                    # A late line for an earlier packet (seen once in
                    # about 700 steps); this packet's own line may
                    # still come within the wait.
                    self.late_lines += 1
                    continue
                return Cutout(
                    packet, _channel(fields[2:4]), _channel(fields[4:10]), False
                )
            # "senddcc pNN" is the buffer level; anything else is noise.
        return Cutout(packet, b"", b"", False)

    def _fill(self) -> None:
        """Keep packets flowing: the decoder's refresh, so that late
        replies have cutouts to land in and the window fills, or an
        idle so that the mode does not time out. The keep-alive idle's
        cutout is not recorded: it is the driver's, not a scenario's,
        and the KLUG reports nothing for its own idles either."""
        while not self._stop.is_set():
            with self.lock:
                if self.drive is not None:
                    addr, speed = self.drive
                    self.stream.append(
                        self._lockstep(bytes([addr, 0x3F, 0x80 | speed]))
                    )
                elif time.monotonic() - self._last_send > KEEP_ALIVE_S:
                    self._lockstep(IDLE)
            time.sleep(0.002)

    # -- the Controller interface --

    def describe(self) -> dict[str, str]:
        return {
            "driver": "zimo-klug",
            "transport": f"serial {self.path}",
            "build": self.build,
        }

    def send(self, packet: bytes, repeat: int) -> None:
        if len(packet) + 1 > MAX_PACKET:
            raise ControllerError(f"packet of {len(packet)} bytes is too long")
        with self.lock:
            for _ in range(repeat):
                self.stream.append(self._lockstep(packet))

    def mark(self) -> Cursor:
        with self.lock:
            return len(self.stream)

    def cutouts(self, since: Cursor) -> tuple[list[Cutout], Cursor]:
        with self.lock:
            return self.stream[since:], len(self.stream)

    def lost(self) -> int:
        return 0  # the KLUG numbers nothing, so a loss cannot be seen

    def power_cut(self, seconds: float) -> None:
        with self.lock:
            reply = self._ask("RESET")
            if reply != "OK":
                raise ControllerError(
                    f"power cut failed: the KLUG answered {reply!r} to RESET, "
                    "not OK; steps that need a power cut cannot run on this "
                    "station"
                )
            time.sleep(seconds)
            self._track_on()

    def close(self) -> None:
        self._stop.set()
        self._filler.join(timeout=2.0)
        with self.lock:
            self.port.write("RESET")  # track off
            self.port.read_line(0.5)
            self.port.close()
