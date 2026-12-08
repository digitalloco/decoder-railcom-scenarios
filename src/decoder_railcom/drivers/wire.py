"""The wire log: every line that crosses a station link, both ways.

A run on someone else's station can only be diagnosed from what it
sent back, so a driver writes every line it sends and every line it
receives here, before parsing, with a time and a direction. Lines the
parser rejects are therefore in the log as they came. The runner adds
notes (scenario and step names, the result lines) so the log can be
read beside log.txt, and the replay link (drivers/replay.py) can play
the station's side of a log back to the driver.

One line per entry:

    <us> <dir> <text>

`us` is microseconds since the log was opened, on the host's clock.
`dir` is `>` for host to station, `<` for station to host and `#` for
a note. `text` is the line without its line end; a byte outside
printable ASCII is written `\\xNN` and a backslash `\\\\`, so a log
line can always be turned back into the bytes that were on the wire.
"""

from __future__ import annotations

import datetime
import threading
import time
from typing import TextIO

SENT = ">"
RECEIVED = "<"
NOTE = "#"


def escape(data: bytes) -> str:
    """Printable ASCII as it is, a backslash doubled, anything else
    as \\xNN."""
    out = []
    for b in data:
        if b == 0x5C:
            out.append("\\\\")
        elif 0x20 <= b < 0x7F:
            out.append(chr(b))
        else:
            out.append(f"\\x{b:02x}")
    return "".join(out)


def unescape(text: str) -> bytes:
    """The bytes escape() was given."""
    out = bytearray()
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\" and text[i + 1 : i + 2] == "\\":
            out.append(0x5C)
            i += 2
        elif c == "\\" and text[i + 1 : i + 2] == "x":
            out.append(int(text[i + 2 : i + 4], 16))
            i += 4
        else:
            out.append(ord(c))
            i += 1
    return bytes(out)


class WireLog:
    """Writes the log; safe to call from a driver's reader thread and
    the runner at once. With no file it does nothing, so a driver can
    always call it. Flushed after every line, so a run that stops
    leaves the log complete up to that point."""

    def __init__(self, out: TextIO | None) -> None:
        self.out = out
        self._lock = threading.Lock()
        self._start = time.monotonic_ns()
        now = datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")
        self.note(f"wire log opened {now}")

    def us_at(self, monotonic: float) -> int:
        """A time.monotonic() reading on the log's scale, in us."""
        return round(monotonic * 1e6) - self._start // 1000

    def sent(self, data: bytes) -> None:
        self._write(SENT, escape(data))

    def received(self, data: bytes) -> None:
        self._write(RECEIVED, escape(data))

    def note(self, text: str) -> None:
        """A note; a multi-line note becomes one entry per line."""
        for line in text.splitlines() or [""]:
            self._write(NOTE, line)

    def _write(self, direction: str, text: str) -> None:
        if self.out is None:
            return
        us = (time.monotonic_ns() - self._start) // 1000
        with self._lock:
            self.out.write(f"{us:>12} {direction} {text}\n")
            self.out.flush()


def read_log(text: str) -> list[tuple[int, str, bytes]]:
    """A wire log's entries as (us, direction, bytes); notes keep
    their text as bytes too. Lines that are not entries are skipped."""
    entries = []
    for line in text.splitlines():
        parts = line.lstrip().split(" ", 2)
        if len(parts) < 2 or not parts[0].isdigit():
            continue
        body = parts[2] if len(parts) == 3 else ""
        if parts[1] == NOTE:
            entries.append((int(parts[0]), NOTE, body.encode()))
        elif parts[1] in (SENT, RECEIVED):
            entries.append((int(parts[0]), parts[1], unescape(body)))
    return entries
