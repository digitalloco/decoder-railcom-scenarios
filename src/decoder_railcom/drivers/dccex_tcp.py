"""DCC-EX command station over TCP, with a RailCom reader ring.

Needs <M> with up to 15 bytes (DCC-EX pull request #574, in the
development releases from 5.9.23) and a RailCom reader that answers
<J RC>, <J RC n> and <C RC EMPTY> (the public railcom-uart-reader
branch on github.com/digitalloco/CommandStation-EX). The repeat count
n in <M n ...> is honoured only on the author's bench build; stock
DCC-EX ignores it. See docs/reference/controllers.md for the record format.

Everything DCC-EX stays in this file: command strings, the ring's
sequence numbers, its modulo-32768 poll argument and its reply cap.
"""

from __future__ import annotations

import re
import socket
import sys
import time

from decoder_railcom.drivers.base import ControllerError, Cursor, Cutout
from decoder_railcom.drivers.wire import WireLog

_RECORD = re.compile(r"<jRC (\d+) (\S+) (\S+) (\S+) (\d+)>")
_TRAILER = re.compile(r"<jRC\* (\d+) (\d+) (\d+) (\d+)>")
# The parser hashes the keyword L to 76, so <J RC 76 a> is <J RC L a>.
_KEYWORD_L = 76
_STALL_S = 30.0


def _field(text: str) -> bytes:
    return b"" if text == "-" else bytes.fromhex(text)


class DccexTcp:
    def __init__(
        self,
        host: str,
        port: int,
        drive: tuple[int, int] | None = (3, 20),
        wire: WireLog | None = None,
    ) -> None:
        self.host, self.port, self.drive = host, port, drive
        # Every command and every chunk received, split at line ends; a
        # line cut by a chunk boundary shows as two entries.
        self.wire = wire if wire is not None else WireLog(None)
        self.wire.note(f"link tcp {host}:{port}")
        self.s = socket.create_connection((host, port), timeout=5)
        self._rx(0.5)
        # Silent cutouts must be recorded, or silence cannot be told
        # from a cutout that never happened.
        self._cmd("<C RC EMPTY ON>", 0.3)
        self._bench()

    def _bench(self) -> None:
        """Track A on with the cutout, and the loco running if asked."""
        self._cmd("<= A RAILCOM>", 0.3)
        self._cmd("<1 A>", 0.3)
        if self.drive is not None:
            addr, speed = self.drive
            self._cmd(f"<t {addr} {speed} 1>", 0.3)

    def _rx(self, wait: float) -> str:
        self.s.settimeout(wait)
        out = b""
        try:
            while True:
                d = self.s.recv(65536)
                if not d:
                    break
                out += d
        except TimeoutError:
            pass
        for line in out.splitlines():
            self.wire.received(line)
        return out.decode(errors="replace")

    def _cmd(self, c: str, wait: float = 0.8) -> str:
        self.wire.sent(c.encode())
        self.s.sendall(c.encode())
        return self._rx(wait)

    @staticmethod
    def _trailer(text: str) -> tuple[int, int, int, int]:
        """first, last, empty, dropped from the <jRC*> trailer."""
        m = _TRAILER.search(text)
        if m is None:
            raise ControllerError(f"no <jRC*> trailer in reply: {text!r}")
        first, last, empty, dropped = (int(x) for x in m.groups())
        return first, last, empty, dropped

    # -- the Controller interface --

    def describe(self) -> dict[str, str]:
        text = self._cmd("<s>", 1.0)
        info = [ln for ln in re.findall(r"<[^>]*>", text) if ln.startswith("<i")]
        return {
            "driver": "dccex-tcp",
            "transport": f"tcp {self.host}:{self.port}",
            "build": " ".join(info),
        }

    def send(self, packet: bytes, repeat: int) -> None:
        hexs = " ".join(f"{b:02X}" for b in packet)
        reply = self._cmd(f"<M {repeat:X} {hexs}>", 0.3)
        refused = [ln for ln in re.findall(r"<[^>]*>", reply) if ln.startswith("<X")]
        if refused:
            raise ControllerError(f"station refused <M {repeat:X} {hexs}>")

    def _poll(self, c: str, wait: float) -> str:
        """A ring command's reply, riding out a Wi-Fi drop of up to _STALL_S."""
        text = self._cmd(c, wait)
        deadline = time.monotonic() + _STALL_S
        while _TRAILER.search(text) is None and time.monotonic() < deadline:
            text += self._cmd(c, 2.0)
        return text

    def mark(self) -> Cursor:
        return self._trailer(self._poll("<J RC>", 0.3))[1]

    def cutouts(self, since: Cursor) -> tuple[list[Cutout], Cursor]:
        # The station takes n modulo 32768 and caps a reply at about
        # 3 kB; the trailer's `last` is where to continue.
        n = since % 32768
        if n == _KEYWORD_L:
            n -= 1  # the seq check below drops the extra record
        text = self._poll(f"<J RC {n}>", 0.4)
        out = []
        last = since
        for seq, pkt, c1, c2, frm in _RECORD.findall(text):
            if int(seq) < since:
                continue
            last = int(seq) + 1
            packet = _field(pkt)[:-1]  # drop the XOR byte the station adds
            out.append(Cutout(packet, _field(c1), _field(c2), int(frm) != 0))
        self.wire.note(f"cutouts from {since}: {len(out)}")
        if _TRAILER.search(text) is None:
            # A cut-short reply loses nothing: the next poll resumes after
            # the last whole record.
            print(f"poll {since}: no trailer, resuming at {last}", file=sys.stderr)
            return out, last
        return out, self._trailer(text)[1]

    def lost(self) -> int:
        # The ring can overwrite records not yet polled; this driver does
        # not check for that, so no loss is ever reported.
        return 0

    def power_cut(self, seconds: float) -> None:
        self._cmd("<0 A>", 0.2)
        time.sleep(seconds)
        self._cmd("<1 A>", 0.2)

    def close(self) -> None:
        self._bench()
        self._cmd("<C RC EMPTY OFF>", 0.3)
        self.s.close()
