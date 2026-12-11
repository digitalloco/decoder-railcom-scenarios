"""A test station in software, speaking level 1 of the protocol.

`FakeStation` is the protocol: it answers each command line and makes
the C record for each cutout. Track time passes only when the driver
reads and nothing is waiting, which then gives one cutout of the
station's IDLE packet, so a test is deterministic. The station sends
no packet of its own but that one. `FakeLink` puts it behind the driver's
Link interface; `serve_tcp` behind a socket, for the TCP link.
"""

from __future__ import annotations

import socket
import threading
import time
from collections import deque

from fake_controller import ScriptedDecoder

from decoder_railcom.drivers.base import Cutout

IDLE = Cutout(bytes([0xFF, 0x00]), b"", b"", False)


def xor(packet: bytes) -> int:
    x = 0
    for b in packet:
        x ^= b
    return x


def _hex(data: bytes) -> str:
    return data.hex().upper() or "-"


class FakeStation:
    """`script` and `answers` have the same form as FakeController's:
    for a packet, the cutouts each copy of it produces, the first being
    its own, a cutout for another packet being a late reply; and the
    decoder's replies, in turn, to a packet the script does not cover.
    When nothing is queued the station sends its IDLE packet, with
    nothing heard.

    SEND and IDLE carry the XOR byte. The fake is a station that cannot
    send a wrong XOR byte: it answers BADXOR and sends nothing. The
    script, `refuse` and the IDLE packet hold packets without it."""

    def __init__(
        self,
        script: dict[bytes, list[Cutout]] | None = None,
        answers: list[Cutout] | None = None,
        seq: int = 812,
        caps: str = "ID",
        busy: int = 0,
        refuse: set[bytes] | None = None,
    ) -> None:
        self.decoder = ScriptedDecoder(script or {}, answers)
        self.idle = IDLE
        self.seq = seq
        self.caps = caps
        self.busy = busy  # how many SENDs to answer BUSY first
        self.refuse = refuse or set()
        self.received: list[str] = []
        self.skip = 0  # seq numbers to lose before the next record

    @property
    def script(self) -> dict[bytes, list[Cutout]]:
        return self.decoder.script

    def record(self, sid: str, c: Cutout) -> bytes:
        self.seq = (self.seq + self.skip) % 65536
        self.skip = 0
        full = c.packet + bytes([xor(c.packet)])
        flags = "F" if c.framing_error else "."
        line = f"C {self.seq} {sid} {_hex(full)} {_hex(c.ch1)} {_hex(c.ch2)} {flags}"
        self.seq = (self.seq + 1) % 65536
        return line.encode()

    def tick(self) -> bytes:
        return self.record("-", self.idle)

    def handle(self, line: str) -> list[bytes]:
        self.received.append(line)
        f = line.split()
        if not f:
            return []
        word = f[0]
        if word == "HELLO":
            return [
                f"OK HELLO 1 name=Fake fw=0.1 caps={self.caps} maxlen=16 queue=4".encode()
            ]
        if word == "IDLE":
            if f[1] == "-":
                packet = b"\xff\x00"
            else:
                full = bytes.fromhex(f[1])
                if xor(full) != 0:
                    return [b"ERR IDLE BADXOR"]
                packet = full[:-1]
            self.idle = Cutout(packet, b"", b"", False)
            return [b"OK IDLE"]
        if word == "PWR":
            return [b"OK PWR"]
        if word == "SEND":
            sid, count, full = f[1], int(f[2]), bytes.fromhex(f[3])
            if len(full) > 16:
                return [f"ERR SEND {sid} TOOLONG".encode()]
            if xor(full) != 0:
                return [f"ERR SEND {sid} BADXOR".encode()]
            packet = full[:-1]
            if packet in self.refuse:
                return [f"ERR SEND {sid} REFUSED".encode()]
            if self.busy:
                self.busy -= 1
                return [f"ERR SEND {sid} BUSY".encode()]
            out = [f"OK SEND {sid}".encode()]
            out += [self.tick() for _ in range(3)]  # it takes a while
            for _ in range(count):
                for c in self.decoder.copy(packet):
                    own = c.packet == packet and "ID" in self.caps
                    out.append(self.record(sid if own else "-", c))
            return out
        return [f"ERR {word} UNKNOWN".encode()]


class FakeLink:
    """The station behind the driver's Link interface."""

    def __init__(self, station: FakeStation) -> None:
        self.name = "fake"
        self.station = station
        self.out: deque[bytes] = deque()
        self.lock = threading.Lock()
        self.written: list[bytes] = []

    def push(self, line: bytes) -> None:
        """Put a raw line into the station's output, for bad lines."""
        with self.lock:
            self.out.append(line)

    def write(self, data: bytes) -> None:
        with self.lock:
            self.written.append(data)
            for line in data.decode().splitlines():
                self.out.extend(self.station.handle(line))

    def read_line(self, timeout: float) -> bytes | None:
        with self.lock:
            if self.out:
                return self.out.popleft()
        # Nothing waiting: an idle cutout, at about 2 ms each so
        # the driver's reader thread does not spin.
        # A line queued by a write meanwhile goes first, or its seq would
        # come after the tick's.
        time.sleep(0.002)
        with self.lock:
            if self.out:
                return self.out.popleft()
            return self.station.tick()

    def close(self) -> None:
        pass


def serve_tcp(station: FakeStation) -> tuple[int, threading.Thread]:
    """Serve one connection on a free localhost port; returns the port.
    Idle records go out every 5 ms, as from a track."""
    server = socket.create_server(("127.0.0.1", 0))
    port = server.getsockname()[1]

    def run() -> None:
        conn, _ = server.accept()
        conn.settimeout(0.005)
        buffer = b""
        with conn:
            while True:
                try:
                    data = conn.recv(4096)
                    if not data:
                        break
                    buffer += data
                except TimeoutError:
                    pass
                except OSError:
                    break
                out: list[bytes] = []
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    out.extend(station.handle(line.decode().strip()))
                out.append(station.tick())
                try:
                    conn.sendall(b"".join(x + b"\r\n" for x in out))
                except OSError:
                    break
        server.close()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return port, thread
